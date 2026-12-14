"""Command line for the Asana work picker.

``plan`` (and ``dry-run``) never write. Write commands change one card, or
the custom fields of a matched project, and only when ``--dry-run`` is absent.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from asana_work_picker.actions import (
    advice_comment,
    claim_comment,
    claim_values,
    field_gids,
    status_comment,
    status_values,
    stuck_values,
    unclaim_comment,
    unclaim_values,
)
from asana_work_picker.advisor import (
    AdvisorClient,
    AdvisorResult,
    ambiguity_question,
    consult,
    decide_action,
    score_assessment,
)
from asana_work_picker.asana import AsanaClient, require_token, task_from_payload
from asana_work_picker.board import (
    attach_ancestors,
    discover_projects,
    iter_tasks,
    load_board,
    select_board,
)
from asana_work_picker.config import Config, load_config
from asana_work_picker.errors import WorkPickerError
from asana_work_picker.escalate import escalate, resolve_slack, reuse_or_create
from asana_work_picker.fields import ensure_project_fields
from asana_work_picker.github_probe import GithubProbe
from asana_work_picker.land import LandFacts, land_decision
from asana_work_picker.model import Project, Task
from asana_work_picker.select import (
    card_scope_block,
    final_claim_block,
    plan_cards,
    render_plan,
    target_repo_block,
)
from asana_work_picker.summary import format_summary
from asana_work_picker.textutil import STUCK_MARKER, repo_hints


def main(
    argv: list[str] | None = None,
    *,
    client: AsanaClient | None = None,
    probe: GithubProbe | None = None,
    advisor: AdvisorClient | None = None,
    slack=None,
    now: str | None = None,
) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command in ("plan", "dry-run"):
            return _plan(args, client, probe)
        if args.command == "ensure-fields":
            return _ensure(args, client)
        if args.command == "decide":
            return _decide(args, client, advisor)
        if args.command == "claim":
            return _claim(args, client, now, probe)
        if args.command == "set-status":
            return _set_status(args, client, now)
        if args.command == "unclaim":
            return _unclaim(args, client, now)
        if args.command == "comment":
            return _comment(args, client)
        if args.command == "note-advice":
            return _note_advice(args, client, now)
        if args.command == "escalate":
            return _escalate(args, client, probe, slack, now)
        if args.command == "land-check":
            return _land(args)
        if args.command == "summary":
            return _summary(args, client)
    except WorkPickerError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    parser.error("unknown command")
    return 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="asana_work_picker")
    parser.add_argument("--config", default="")
    sub = parser.add_subparsers(dest="command", required=True)

    plan = sub.add_parser("plan", help="Read-only pick list")
    _common(plan)
    _plan_flags(plan)
    dry = sub.add_parser("dry-run", help="Alias of plan")
    _common(dry)
    _plan_flags(dry)

    ensure = sub.add_parser("ensure-fields", help="Add missing fields and options")
    _common(ensure)
    ensure.add_argument("--dry-run", action="store_true")

    decide = sub.add_parser("decide", help="Score one card after a read-only scan")
    _common(decide)
    decide.add_argument("--task", required=True)
    decide.add_argument("--assessment", required=True, help="JSON object from the feasibility scan")
    decide.add_argument("--dry-run", action="store_true")

    claim = sub.add_parser("claim")
    _common(claim)
    claim.add_argument("--task", required=True)
    claim.add_argument("--dry-run", action="store_true")

    status = sub.add_parser("set-status")
    _common(status)
    status.add_argument("--task", required=True)
    status.add_argument(
        "--status",
        required=True,
        choices=("todo", "in_progress", "needs_review", "stuck", "done"),
    )
    status.add_argument("--pr-url", default="")
    status.add_argument("--dry-run", action="store_true")

    unclaim = sub.add_parser("unclaim")
    _common(unclaim)
    unclaim.add_argument("--task", required=True)
    unclaim.add_argument("--reason", required=True)
    unclaim.add_argument("--dry-run", action="store_true")

    comment = sub.add_parser("comment")
    _common(comment)
    comment.add_argument("--task", required=True)
    comment.add_argument("--text", required=True)
    comment.add_argument("--dry-run", action="store_true")

    advice = sub.add_parser("note-advice")
    _common(advice)
    advice.add_argument("--task", required=True)
    advice.add_argument("--question", required=True)
    advice.add_argument("--gist", required=True)
    advice.add_argument("--dry-run", action="store_true")

    escalated = sub.add_parser("escalate")
    _common(escalated)
    escalated.add_argument("--task", required=True)
    escalated.add_argument("--reason", required=True)
    escalated.add_argument("--repo", default="")
    escalated.add_argument("--dry-run", action="store_true")

    land = sub.add_parser("land-check")
    _common(land)
    land.add_argument("--policy", choices=("needs-review", "merge"))
    land.add_argument("--ci-green", action="store_true")
    land.add_argument("--threads", type=int, default=0)
    land.add_argument("--draft", action="store_true")
    land.add_argument("--title", default="")
    land.add_argument("--label", action="append", default=[])
    land.add_argument("--repo", default="")
    land.add_argument("--blast", choices=("low", "high"), default="high")
    land.add_argument("--advice", default="")

    summary = sub.add_parser("summary")
    _common(summary)
    summary.add_argument("--from", dest="source", required=True)
    summary.add_argument("--dry-run", action="store_true")
    return parser


def _common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", default=argparse.SUPPRESS)


def _plan_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--completed-gid", action="append", default=[])
    parser.add_argument("--in-flight", type=int, default=0)


def _plan(args, client, probe) -> int:
    config = _config(args)
    asana = _client(client)
    github = probe or _probe(config)
    board = load_board(asana, config, dry_run=True)
    hits, states = _signals(github, board.roots)
    selection = select_board(
        board,
        config,
        me_gid=asana.me(),
        hits=hits,
        issue_states=states,
        completed_extra=set(args.completed_gid or []),
        in_flight=args.in_flight,
    )
    payload = _payload(config, board, selection, github.warning, args.in_flight)
    if args.format == "json":
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        if github.warning:
            print(github.warning)
        print(
            render_plan(
                selection,
                payload["field_changes"],
                max_in_flight=config.max_prs_in_flight,
                in_flight=args.in_flight,
            )
        )
    return 0


def _ensure(args, client) -> int:
    config = _config(args)
    asana = _client(client)
    workspace_gid = asana.resolve_workspace(config.workspace, config.workspace_gid)
    projects = discover_projects(asana, config, workspace_gid)
    changes = []
    for project in projects:
        changes.extend(
            ensure_project_fields(
                asana,
                workspace_gid,
                project,
                config,
                dry_run=args.dry_run,
            )
        )
    print(json.dumps([change.as_dict() for change in changes], indent=2))
    return 0


def _decide(args, client, advisor) -> int:
    config = _config(args)
    asana = _client(client)
    assessment = json.loads(args.assessment)
    if not isinstance(assessment, dict):
        raise WorkPickerError("assessment must be a JSON object")
    task = _one_task(asana, config, args.task)
    ancestor = _ancestor_block(_claim_root(asana, config, args.task), config, asana.me(), args.task)
    if ancestor == "hold" or card_scope_block(task, config):
        score = "out-of-scope"
        advice = AdvisorResult(status="not_needed")
        action = "skip"
    else:
        score = score_assessment(task, assessment, config)
        question = ambiguity_question(task, assessment) if score == "unclear" else ""
        if score == "unclear":
            advice = consult(config, question, task, advisor, dry_run=args.dry_run)
        else:
            advice = AdvisorResult(status="not_needed")
        action = decide_action(score, advice)
    print(
        json.dumps(
            {
                "task": task.name,
                "score": score,
                "action": action,
                "claim_allowed": action == "claim",
                "advisor": advice.as_dict(),
            },
            indent=2,
        )
    )
    return 0


def _claim(args, client, now, probe) -> int:
    config = _config(args)
    asana = _client(client)
    root = _claim_root(asana, config, args.task)
    github = probe or _probe(config)
    hits, states = _signals(github, [root])
    # The search above can take long enough for another runner to claim the
    # card. Read the card again and decide from that read.
    if not _claim_allowed(asana, config, args.task, hits, states):
        raise WorkPickerError("task is not eligible to claim")

    def guard(task: Task) -> None:
        if final_claim_block(task, config, asana.me(), hits, states):
            raise WorkPickerError("task is not eligible to claim")
        # Field setup sits between reads. Re-load the parent chain before writing.
        if not _claim_allowed(asana, config, args.task, hits, states):
            raise WorkPickerError("task is not eligible to claim")

    task, fields = _prepared(
        asana, config, args.task, write_fields=not args.dry_run, guard=guard
    )
    values = claim_values(config, fields)
    text = claim_comment(config, _stamp(now))
    if args.dry_run:
        print(json.dumps({"dry_run": True, "comment": text, "fields_set": sorted(values)}, indent=2))
        return 0
    asana.update_custom_fields(task.gid, values)
    asana.add_comment(task.gid, text)
    print(text)
    return 0


def _set_status(args, client, now) -> int:
    config = _config(args)
    asana = _client(client)
    preview = _one_task(asana, config, args.task)
    if preview.worker_name and preview.worker_name != config.worker_label:
        raise WorkPickerError("task is owned by another runner")
    if preview.assignee_gid and preview.assignee_gid != asana.me():
        raise WorkPickerError("task is assigned to someone else")

    def guard(task: Task) -> None:
        if task.worker_name and task.worker_name != config.worker_label:
            raise WorkPickerError("task is owned by another runner")
        if task.assignee_gid and task.assignee_gid != asana.me():
            raise WorkPickerError("task is assigned to someone else")

    task, fields = _prepared(
        asana, config, args.task, write_fields=not args.dry_run, guard=guard
    )
    values = status_values(config, fields, args.status)
    text = status_comment(config, args.status, _stamp(now), args.pr_url)
    if args.dry_run:
        print(json.dumps({"dry_run": True, "comment": text}, indent=2))
        return 0
    completed = True if args.status == "done" else False if args.status == "todo" else None
    asana.update_task(task.gid, custom_fields=values, completed=completed)
    asana.add_comment(task.gid, text)
    print(text)
    return 0


def _unclaim(args, client, now) -> int:
    config = _config(args)
    asana = _client(client)

    def guard(task: Task) -> None:
        if task.worker_name != config.worker_label:
            raise WorkPickerError("task is owned by another runner")

    task, fields = _prepared(asana, config, args.task, write_fields=False, guard=guard)
    values = unclaim_values(config, fields, current_bot=task.responsible_bot)
    text = unclaim_comment(config, _stamp(now), args.reason)
    if args.dry_run:
        print(json.dumps({"dry_run": True, "comment": text}, indent=2))
        return 0
    asana.update_task(task.gid, custom_fields=values, completed=False)
    asana.add_comment(task.gid, text)
    print(text)
    return 0


def _comment(args, client) -> int:
    config = _config(args)
    _ = config
    asana = _client(client)
    if args.dry_run:
        print(args.text)
        return 0
    asana.add_comment(args.task, args.text)
    print(args.text)
    return 0


def _note_advice(args, client, now) -> int:
    config = _config(args)
    text = advice_comment(config, _stamp(now), args.question, args.gist)
    if args.dry_run:
        print(text)
        return 0
    asana = _client(client)
    asana.add_comment(args.task, text)
    print(text)
    return 0


def _escalate(args, client, probe, slack, now) -> int:
    config = _config(args)
    asana = _client(client)
    preview = _one_task(asana, config, args.task)
    if preview.worker_name and preview.worker_name != config.worker_label:
        raise WorkPickerError("task is owned by another runner")
    if preview.assignee_gid and preview.assignee_gid != asana.me():
        raise WorkPickerError("task is assigned to someone else")
    if card_scope_block(preview, config):
        raise WorkPickerError("task is out of scope")
    if target_repo_block(config, args.repo):
        raise WorkPickerError("repo is not allowed")
    root = _claim_root(asana, config, args.task)
    ancestor_block = _ancestor_block(root, config, asana.me(), args.task)
    if ancestor_block == "owned":
        raise WorkPickerError("task is owned by another runner")
    if ancestor_block == "hold":
        raise WorkPickerError("task is out of scope")

    def guard(task: Task) -> None:
        if task.worker_name and task.worker_name != config.worker_label:
            raise WorkPickerError("task is owned by another runner")
        if task.assignee_gid and task.assignee_gid != asana.me():
            raise WorkPickerError("task is assigned to someone else")
        if card_scope_block(task, config):
            raise WorkPickerError("task is out of scope")
        fresh = _ancestor_block(_claim_root(asana, config, args.task), config, asana.me(), args.task)
        if fresh == "owned":
            raise WorkPickerError("task is owned by another runner")
        if fresh == "hold":
            raise WorkPickerError("task is out of scope")

    task, fields = _prepared(
        asana, config, args.task, write_fields=not args.dry_run, guard=guard
    )
    # Missing Status or Worker must fail before any issue, task, or comment.
    stuck = stuck_values(config, fields)
    waiting_gid = ""
    priority_gid = ""
    waiting_unavailable = False
    if config.coordination.waiting_on_owner_project and not args.dry_run:
        try:
            workspace_gid = asana.resolve_workspace(config.workspace, config.workspace_gid)
            waiting_gid = _project_named(
                asana, workspace_gid, config.coordination.waiting_on_owner_project
            )
            if config.coordination.priority_field and config.coordination.priority is not None:
                for field in asana.list_custom_fields(workspace_gid):
                    if field.name == config.coordination.priority_field and field.subtype == "number":
                        priority_gid = field.gid
                        break
        except WorkPickerError:
            waiting_unavailable = True
            waiting_gid = ""
    github = probe or _probe(config)

    def comment_writer(task_gid: str, text: str) -> None:
        asana.add_comment(task_gid, text)

    def task_writer(project_gid: str, name: str, notes: str, custom_fields: dict) -> dict:
        return reuse_or_create(
            asana.task_gid_named,
            asana.create_task,
            project_gid,
            name,
            notes,
            custom_fields,
        )

    def status_writer(task_gid: str) -> None:
        asana.update_custom_fields(task_gid, stuck)

    task = _one_task(asana, config, args.task, _matched_gids(asana, config))
    guard(task)
    result = escalate(
        config,
        task,
        args.reason,
        repo=args.repo,
        project_gid_for_waiting=waiting_gid,
        priority_field_gid=priority_gid,
        dry_run=args.dry_run,
        waiting_unavailable=waiting_unavailable,
        comment_writer=comment_writer,
        task_writer=task_writer,
        status_writer=status_writer,
        github=github,
        slack_post=resolve_slack(slack),
        clock=_stamp(now),
    )
    print(json.dumps(result.as_dict(), indent=2))
    return 0


def _land(args) -> int:
    config = _config(args)
    policy = args.policy or config.land_policy
    decision = land_decision(
        policy,
        LandFacts(
            ci_green=args.ci_green,
            unresolved_threads=args.threads,
            draft=args.draft,
            title=args.title,
            labels=tuple(args.label or []),
            repo=args.repo,
            allow=config.repo_allow,
            deny=config.repo_deny,
            hold_repos=config.hold_repos,
            blast_radius=args.blast,
        ),
        advice=args.advice,
    )
    print(decision)
    return 0


def _summary(args, client) -> int:
    config = _config(args)
    report = json.loads(Path(args.source).read_text(encoding="utf-8"))
    if not isinstance(report, dict):
        raise WorkPickerError("summary file must be a JSON object")
    text = format_summary(report)
    print(text)
    if args.dry_run or not config.summary_task:
        return 0
    asana = _client(client)
    target = config.summary_task
    if not target.isdigit():
        workspace_gid = asana.resolve_workspace(config.workspace, config.workspace_gid)
        projects = discover_projects(asana, config, workspace_gid)
        found = ""
        for project in projects:
            try:
                found = asana.find_task_by_name(project.gid, target)
            except WorkPickerError:
                continue
            if found:
                break
        if not found:
            raise WorkPickerError("summary task was not found on a matched project")
        target = found
    asana.add_comment(target, text)
    return 0


def _claim_allowed(asana: AsanaClient, config: Config, task_gid: str, hits, states) -> bool:
    root = _claim_root(asana, config, task_gid)
    selection = plan_cards(
        [root],
        config,
        me_gid=asana.me(),
        hits=hits,
        issue_states=states,
        edges={},
        names={},
        completed={},
    )
    return task_gid in {task.gid for task in selection.picks}


def _prepared(asana: AsanaClient, config: Config, task_gid: str, *, write_fields: bool, guard=None):
    task = _one_task(asana, config, task_gid, _matched_gids(asana, config))
    if guard is not None:
        guard(task)
    workspace_gid = asana.resolve_workspace(config.workspace, config.workspace_gid)
    if write_fields and config.ensure_fields:
        ensure_project_fields(
            asana,
            workspace_gid,
            Project(gid=task.project_gid, name=task.project_name or task.project_gid),
            config,
            dry_run=False,
        )
    fields = asana.list_project_fields(task.project_gid)
    # Field setup can take long enough for someone else to claim the card.
    # Read it again immediately before the caller writes.
    if guard is not None:
        task = _one_task(asana, config, task_gid, _matched_gids(asana, config))
        guard(task)
    return task, fields


def _one_task(asana: AsanaClient, config: Config, task_gid: str, preferred: set[str] | None = None) -> Task:
    row = asana.get_task(task_gid)
    chosen = preferred if preferred is not None else _matched_gids(asana, config)
    project_gid, project_name, section_name = _project_context(asana, row, chosen)
    return task_from_payload(
        row,
        project_gid=project_gid,
        project_name=project_name,
        section_name=section_name,
        status_field=config.fields.status,
        worker_field=config.fields.worker,
        bot_field=config.fields.responsible_bot,
        sequence=0,
        dependencies=tuple(asana.list_dependencies(task_gid)),
        stories=tuple(asana.list_stories(task_gid)),
        bound_gids=field_gids(config, asana.list_project_fields(project_gid)),
    )


def _membership(row: dict) -> tuple[str, str, str]:
    found = _membership_or_none(row)
    if found is None:
        raise WorkPickerError("task is not in a project")
    return found


def _memberships(row: dict) -> list[tuple[str, str, str]]:
    found: list[tuple[str, str, str]] = []
    for membership in row.get("memberships") or []:
        if not isinstance(membership, dict):
            continue
        project = membership.get("project") or {}
        section = membership.get("section") or {}
        if project.get("gid"):
            found.append(
                (
                    str(project["gid"]),
                    str(project.get("name") or ""),
                    str(section.get("name") or ""),
                )
            )
    return found


def _choose_membership(row: dict, preferred: set[str]) -> tuple[str, str, str] | None:
    found = _memberships(row)
    for item in found:
        if item[0] in preferred:
            return item
    if preferred:
        return None
    return found[0] if found else None


def _membership_or_none(row: dict) -> tuple[str, str, str] | None:
    return _choose_membership(row, set())


def _project_context(asana: AsanaClient, row: dict, preferred: set[str] | None = None) -> tuple[str, str, str]:
    wanted = preferred or set()
    seen: set[str] = set()
    current = row
    while isinstance(current, dict) and current.get("gid") and str(current["gid"]) not in seen:
        seen.add(str(current["gid"]))
        found = _choose_membership(current, wanted)
        if found is not None:
            return found
        parent_gid = str((current.get("parent") or {}).get("gid") or "")
        if not parent_gid:
            break
        current = asana.get_task(parent_gid)
    raise WorkPickerError("task is not in a project")


def _matched_gids(asana: AsanaClient, config: Config) -> set[str]:
    try:
        workspace_gid = asana.resolve_workspace(config.workspace, config.workspace_gid)
        projects = discover_projects(asana, config, workspace_gid)
    except WorkPickerError:
        raise
    except Exception as exc:
        raise WorkPickerError("project discovery failed") from exc
    return {project.gid for project in projects}


def _ancestor_block(root: Task, config: Config, me_gid: str, target: str) -> str:
    """Return ``hold`` or ``owned`` when an ancestor of ``target`` forbids it."""

    def walk(node: Task, hold: str, owned: bool) -> str:
        if node.gid == target:
            if hold:
                return "hold"
            if owned:
                return "owned"
            return ""
        next_hold = hold or _ancestor_hold(node, config)
        next_owned = owned or _ancestor_owned(node, config, me_gid)
        for child in node.children:
            found = walk(child, next_hold, next_owned)
            if found:
                return found
        return ""

    return walk(root, "", False)


def _ancestor_hold(task: Task, config: Config) -> str:
    return card_scope_block(task, config)


def _ancestor_owned(task: Task, config: Config, me_gid: str) -> bool:
    if task.worker_name and task.worker_name != config.worker_label:
        return True
    if task.assignee_gid and task.assignee_gid != me_gid:
        return True
    return False


def _claim_root(asana: AsanaClient, config: Config, task_gid: str) -> Task:
    leaf = _branch(asana, config, task_gid, set())
    return attach_ancestors(asana, config, leaf, matched=_matched_gids(asana, config))


def _branch(asana: AsanaClient, config: Config, gid: str, seen: set[str]) -> Task:
    if gid in seen:
        raise WorkPickerError("task parent cycle")
    seen.add(gid)
    row = asana.get_task(gid)
    project_gid, project_name, section_name = _project_context(asana, row, _matched_gids(asana, config))
    children = []
    for child_gid, done in asana.list_subtasks(gid):
        if done or child_gid in seen:
            continue
        children.append(_branch(asana, config, child_gid, seen))
    return task_from_payload(
        row,
        project_gid=project_gid,
        project_name=project_name,
        section_name=section_name,
        status_field=config.fields.status,
        worker_field=config.fields.worker,
        bot_field=config.fields.responsible_bot,
        sequence=0,
        children=tuple(children),
        dependencies=tuple(asana.list_dependencies(gid)),
        stories=tuple(asana.list_stories(gid)),
        bound_gids=field_gids(config, asana.list_project_fields(project_gid)),
    )


def _project_named(asana: AsanaClient, workspace_gid: str, name: str) -> str:
    for project in asana.list_projects(workspace_gid):
        if project.name == name:
            return project.gid
    raise WorkPickerError("waiting-on-owner project was not found")


def _signals(probe: GithubProbe, roots: list[Task]):
    hits: dict[str, tuple[str, ...]] = {}
    texts: list[str] = []
    for task in iter_tasks(roots):
        hits[task.gid] = probe.search(
            task.gid, task.name, repos=repo_hints(task.notes, task.name)
        )
        for story in task.stories:
            if STUCK_MARKER in story.text:
                texts.append(story.text)
    return hits, probe.states_for_tasks(texts)


def _payload(config: Config, board, selection, warning: str, in_flight: int) -> dict:
    return {
        "dry_run": True,
        "writes": False,
        "in_flight": in_flight,
        "max_prs_in_flight": config.max_prs_in_flight,
        "land_policy": config.land_policy,
        "projects": [project.name for project in board.projects],
        "field_changes": [change.as_dict() for change in board.field_changes],
        "picks": [_brief(task) for task in selection.picks],
        "deferred_ready": [_brief(task) for task in selection.deferred_ready],
        "later_waves": [[_brief(task) for task in wave] for wave in selection.later_waves],
        "blocked": [
            {"name": task.name, "gid": task.gid, "waiting_on": list(waiting)}
            for task, waiting in selection.blocked
        ],
        "cycles": [list(cycle) for cycle in selection.cycles],
        "resumes": [task.name for task in selection.resumes],
        "skipped": [{"name": task.name, "reason": reason} for task, reason in selection.skipped],
        "advisor": {
            "enabled": config.advisor.enabled,
            "server": config.advisor.server,
            "tool": config.advisor.tool,
            "timeout_seconds": config.advisor.timeout_seconds,
        },
        "coordination": {
            "comment": config.coordination.comment,
            "waiting_on_owner_project": config.coordination.waiting_on_owner_project,
            "github_issue": config.coordination.github_issue,
            "slack_webhook_env": config.coordination.slack_webhook_env,
            "priority_field": config.coordination.priority_field,
        },
        "github_warning": warning,
    }


def _brief(task: Task) -> dict:
    return {
        "gid": task.gid,
        "name": task.name,
        "project": task.project_name,
        "section": task.section_name,
    }


def _probe(config: Config) -> GithubProbe:
    return GithubProbe(hidden_env=(config.coordination.slack_webhook_env,))


def _config(args) -> Config:
    chosen = getattr(args, "config", "") or ""
    path = Path(chosen) if chosen else _default_config_path()
    return load_config(path)


def _default_config_path() -> Path:
    cwd = Path.cwd() / "work-picker.config.yaml"
    if cwd.is_file():
        return cwd
    plugin = Path(__file__).resolve().parents[1] / "work-picker.config.yaml"
    if plugin.is_file():
        return plugin
    return cwd


def _client(client: AsanaClient | None) -> AsanaClient:
    if client is not None:
        return client
    return AsanaClient(require_token())


def _stamp(now: str | None) -> str:
    if now:
        return now
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
