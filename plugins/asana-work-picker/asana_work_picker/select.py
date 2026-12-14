"""Choose which cards a run may pick.

The function is pure: callers pass the tasks, dependency edges, and any
completions already recorded in this run. Cycles are reported and left
unpicked. A card blocked by unfinished work stays blocked until that work
is complete, including work this runner has just marked done.
"""

from __future__ import annotations

import re

from asana_work_picker.config import Config
from asana_work_picker.model import Selection, Task
from asana_work_picker.textutil import (
    RUNNER_PREFIX,
    STUCK_MARKER,
    contains_pattern,
    issue_urls,
    linked_work,
    repo_hints,
)


def plan_cards(
    roots: list[Task],
    config: Config,
    *,
    me_gid: str,
    hits: dict[str, tuple[str, ...]],
    issue_states: dict[str, str],
    edges: dict[str, tuple[str, ...]],
    names: dict[str, str],
    completed: dict[str, bool],
    completed_extra: set[str] | None = None,
    in_flight: int = 0,
) -> Selection:
    extra = set(completed_extra or ())
    leaves: list[Task] = []
    skipped: list[tuple[Task, str]] = []
    resumes: list[Task] = []
    effective: dict[str, tuple[str, ...]] = {}

    def walk(
        task: Task,
        inherited_hold: str,
        inherited_deps: tuple[str, ...],
        inherited_skip: str,
    ) -> None:
        hold = inherited_hold or _hold(task, config)
        section_skip = "" if inherited_skip else _section_skip(task, config)
        own_deps = tuple(
            dep.gid
            for dep in task.dependencies
            if not dep.completed and dep.gid not in extra
        )
        deps = tuple(dict.fromkeys((*inherited_deps, *own_deps, *edges.get(task.gid, ()))))
        deps = tuple(
            gid
            for gid in deps
            if gid not in extra and not completed.get(gid, False)
        )
        own_reason = _skip_reason(task, config, me_gid, hits, issue_states)
        # Section is a filter on this card. It must not hide a parent's
        # ownership or stuck state from that parent's children, and it must
        # still block a card that would otherwise be picked or resumed.
        if section_skip and own_reason in ("", "resume"):
            reason = inherited_skip or section_skip
        else:
            reason = inherited_skip or own_reason
        repo_reason = _repo_policy(task, config)
        children = tuple(child for child in task.children if not child.completed)
        if children:
            child_skip = inherited_skip
            if hold:
                child_skip = child_skip or "hold"
            if repo_reason:
                child_skip = child_skip or repo_reason
            elif reason == "stuck":
                child_skip = child_skip or "parent_stuck"
            elif reason and reason not in ("resume", "section"):
                child_skip = child_skip or f"parent_{reason}"
            # An answered stuck parent is not a claim on its subtasks,
            # unless a hold or repo rule still applies.
            passed_skip = "" if reason == "resume" and not child_skip else child_skip
            skipped.append((task, repo_reason or "parent_has_incomplete_subtasks"))
            # Dependencies on this card's own subtasks stay in the cycle
            # graph. They are not prerequisites for those subtasks.
            descendants = _descendant_gids(task)
            passed_deps = tuple(gid for gid in deps if gid not in descendants)
            for child in children:
                walk(child, hold, passed_deps, passed_skip)
            return
        if task.completed:
            skipped.append((task, "completed"))
            return
        if hold:
            skipped.append((task, "hold"))
            return
        if repo_reason:
            skipped.append((task, repo_reason))
            return
        if reason == "resume":
            resumes.append(task)
            leaves.append(task)
            effective[task.gid] = deps
            return
        if reason:
            skipped.append((task, reason))
            return
        leaves.append(task)
        effective[task.gid] = deps

    for root in roots:
        walk(root, "", (), "")

    by_gid = {task.gid: task for task in leaves}
    for task, _reason in skipped:
        by_gid.setdefault(task.gid, task)
    graph = {gid: effective.get(gid, ()) for gid in effective}
    for gid, blockers in edges.items():
        graph.setdefault(gid, tuple(blockers))
    cycle_lists = find_cycles(
        {
            gid: tuple(
                blocker
                for blocker in blockers
                if blocker not in extra and not completed.get(blocker, False)
            )
            for gid, blockers in graph.items()
        }
    )
    cycle_members: set[str] = set()
    cycles: list[tuple[str, ...]] = []
    for cycle in cycle_lists:
        nodes = tuple(dict.fromkeys(cycle))
        if not nodes:
            continue
        cycle_members.update(nodes)
        cycles.append(tuple(_label(gid, names, by_gid) for gid in nodes))

    eligible = [task for task in leaves if task.gid not in cycle_members]
    for task in leaves:
        if task.gid in cycle_members:
            skipped.append((task, "cycle"))

    done = set(extra) | {gid for gid, flag in completed.items() if flag}
    remaining = list(eligible)
    waves: list[list[Task]] = []
    guard = 0
    while remaining and guard <= len(eligible) + 1:
        guard += 1
        ready = [
            task
            for task in remaining
            if not _open_blockers(effective.get(task.gid, ()), done, completed)
        ]
        if not ready:
            break
        ready.sort(key=lambda task: task.sequence)
        waves.append(ready)
        done.update(task.gid for task in ready)
        ready_ids = {task.gid for task in ready}
        remaining = [task for task in remaining if task.gid not in ready_ids]

    slots = max(0, config.max_prs_in_flight - max(0, in_flight))
    first = waves[0] if waves else []
    pick_ids = {task.gid for task in first[:slots]}
    resumes = [task for task in resumes if task.gid in pick_ids]
    blocked: list[tuple[Task, tuple[str, ...]]] = []
    for task in remaining:
        waiting = _open_blockers(effective.get(task.gid, ()), set(extra) | {
            gid for gid, flag in completed.items() if flag
        }, completed)
        blocked.append((task, tuple(_label(gid, names, by_gid) for gid in waiting)))
    for wave in waves[1:]:
        for task in wave:
            waiting = _open_blockers(
                effective.get(task.gid, ()),
                set(extra) | {gid for gid, flag in completed.items() if flag},
                completed,
            )
            blocked.append((task, tuple(_label(gid, names, by_gid) for gid in waiting)))

    return Selection(
        picks=first[:slots],
        deferred_ready=first[slots:],
        later_waves=waves[1:],
        blocked=blocked,
        cycles=cycles,
        skipped=skipped,
        resumes=resumes,
    )


def find_cycles(edges: dict[str, tuple[str, ...]]) -> list[tuple[str, ...]]:
    """Return each directed cycle as a tuple of node ids, starting node repeated."""
    white, gray, black = 0, 1, 2
    color: dict[str, int] = {}
    cycles: list[tuple[str, ...]] = []

    def walk(node: str, stack: list[str]) -> None:
        color[node] = gray
        stack.append(node)
        for nxt in edges.get(node, ()):
            state = color.get(nxt, white)
            if state == gray:
                start = stack.index(nxt)
                cycles.append(tuple(stack[start:] + [nxt]))
            elif state == white:
                walk(nxt, stack)
        stack.pop()
        color[node] = black

    for node in list(edges):
        if color.get(node, white) == white:
            walk(node, [])
    return _unique_cycles(cycles)


def render_plan(selection: Selection, field_changes: list[dict], *, max_in_flight: int, in_flight: int) -> str:
    lines = [
        f"In flight: {in_flight}. Cap: {max_in_flight}.",
        "Field changes:",
    ]
    if field_changes:
        for change in field_changes:
            option = f" option {change['option']}" if change.get("option") else ""
            lines.append(
                f"  - {change['action']} {change['field']}{option} on {change['project']}"
            )
    else:
        lines.append("  - none")
    lines.append("Would pick now:")
    if selection.picks:
        for index, task in enumerate(selection.picks, 1):
            lines.append(f"  {index}. {task.name} ({task.project_name} / {task.section_name})")
    else:
        lines.append("  - none")
    if selection.deferred_ready:
        lines.append("Ready but over the in-flight cap:")
        for task in selection.deferred_ready:
            lines.append(f"  - {task.name}")
    if selection.later_waves:
        lines.append("Unblocks after a dependency from this board is done:")
        for wave_number, wave in enumerate(selection.later_waves, 2):
            names = ", ".join(task.name for task in wave)
            lines.append(f"  - wave {wave_number}: {names}")
    lines.append("Blocked:")
    if selection.blocked:
        for task, waiting in selection.blocked:
            joined = ", ".join(waiting) if waiting else "an unfinished dependency"
            lines.append(f"  - {task.name} waits on: {joined}")
    else:
        lines.append("  - none")
    lines.append("Cycles:")
    if selection.cycles:
        for cycle in selection.cycles:
            lines.append(f"  - {' -> '.join(cycle)}")
    else:
        lines.append("  - none")
    if selection.resumes:
        lines.append("Resume:")
        for task in selection.resumes:
            lines.append(f"  - {task.name}")
    lines.append("Skipped:")
    if selection.skipped:
        for task, reason in selection.skipped:
            lines.append(f"  - {task.name}: {reason}")
    else:
        lines.append("  - none")
    return "\n".join(lines)


def _unique_cycles(cycles: list[tuple[str, ...]]) -> list[tuple[str, ...]]:
    seen: set[tuple[str, ...]] = set()
    unique: list[tuple[str, ...]] = []
    for cycle in cycles:
        body = cycle[:-1] if cycle and cycle[0] == cycle[-1] else cycle
        if not body:
            continue
        rotations = {body[i:] + body[:i] for i in range(len(body))}
        key = min(rotations)
        if key in seen:
            continue
        seen.add(key)
        unique.append(cycle)
    return unique


def _descendant_gids(task: Task) -> set[str]:
    found: set[str] = set(task.extra_descendants)
    stack = list(task.children)
    while stack:
        child = stack.pop()
        if child.gid in found:
            continue
        found.add(child.gid)
        stack.extend(child.children)
    return found


def _open_blockers(
    blockers: tuple[str, ...],
    done: set[str],
    completed: dict[str, bool],
) -> tuple[str, ...]:
    return tuple(
        gid for gid in blockers if gid not in done and not completed.get(gid, False)
    )


def _label(gid: str, names: dict[str, str], tasks: dict[str, Task]) -> str:
    if gid in tasks and tasks[gid].name:
        return tasks[gid].name
    if gid in names and names[gid]:
        return names[gid]
    return "a task outside this board"


def _section_skip(task: Task, config: Config) -> str:
    if config.sections and task.section_name not in config.sections:
        return "section"
    return ""


def _hold(task: Task, config: Config) -> str:
    if contains_pattern(task.name, config.hold_title):
        return "hold"
    for tag in task.tags:
        if contains_pattern(tag, config.hold_tags):
            return "hold"
    for repo in _repos(task):
        if contains_pattern(repo, config.hold_repos):
            return "hold"
    return ""


def _repos(task: Task) -> tuple[str, ...]:
    return repo_hints(task.notes, task.name)


def final_claim_block(
    task: Task,
    config: Config,
    me_gid: str,
    hits: dict[str, tuple[str, ...]],
    issue_states: dict[str, str],
) -> str:
    """Return why a fresh claim snapshot must not be written, or empty when it may.

    An answered stuck card stays claimable. A move to another status, an
    unanswered stuck card, or a section outside the configured list does not.
    """
    if task.completed:
        return "completed"
    scope = card_scope_block(task, config)
    if scope:
        return scope
    reason = _skip_reason(task, config, me_gid, hits, issue_states)
    section = _section_skip(task, config)
    if section and reason in ("", "resume"):
        return section
    if reason == "resume":
        reason = ""
    if reason:
        return reason
    if any(not dep.completed for dep in task.dependencies):
        return "dependency"
    return ""


def card_scope_block(task: Task, config: Config) -> str:
    """Return hold or repo reason when this card is outside the runner's scope."""
    return _hold(task, config) or _repo_policy(task, config)


_OWNER_REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def target_repo_block(config: Config, repo: str) -> str:
    """Return hold or repo reason when a named owner/name target is outside scope."""
    repo = (repo or "").strip()
    if not repo:
        return ""
    # "TBD" is not a repository. An allow-list must not treat it as supplied.
    if config.repo_allow and _OWNER_REPO.fullmatch(repo) is None:
        return "repo_not_allowed"
    probe = Task(gid="", name="", notes=f"https://github.com/{repo}")
    return _hold(probe, config) or _repo_policy(probe, config)


def _repo_policy(task: Task, config: Config) -> str:
    repos = _repos(task)
    for repo in repos:
        if contains_pattern(repo, config.repo_deny) or contains_pattern(repo, config.hold_repos):
            return "repo_denied"
    if config.repo_allow and repos:
        allowed = {item.lower() for item in config.repo_allow}
        if not any(repo.lower() in allowed for repo in repos):
            return "repo_not_allowed"
    return ""


def _skip_reason(
    task: Task,
    config: Config,
    me_gid: str,
    hits: dict[str, tuple[str, ...]],
    issue_states: dict[str, str],
) -> str:
    evidence = tuple(dict.fromkeys((*hits.get(task.gid, ()), *linked_work(task.notes))))
    if evidence:
        return "existing_work"
    if task.assignee_gid and task.assignee_gid != me_gid:
        return "assigned"
    status = (task.status_name or "").strip()
    todo = config.fields.status_options.todo
    stuck = config.fields.status_options.stuck
    if status and status.lower() == stuck.lower():
        if _stuck_answered(task, issue_states, me_gid):
            if not task.worker_name or task.worker_name == config.worker_label:
                return "resume"
            return "claimed_worker"
        return "stuck"
    if task.worker_name:
        return "claimed_worker"
    if status and status.lower() != todo.lower():
        return "claimed_status"
    return ""


def _runner_story(story, me_gid: str) -> bool:
    if me_gid and story.created_by_gid == me_gid:
        return True
    text = story.text.lstrip()
    return text.startswith(RUNNER_PREFIX) or text.startswith("asana-work-picker")


def _stuck_answered(task: Task, issue_states: dict[str, str], me_gid: str) -> bool:
    comments = [
        story
        for story in task.stories
        if story.text and story.subtype in ("comment", "comment_added", "")
    ]
    stuck = [story for story in comments if STUCK_MARKER in story.text]
    if not stuck:
        return False
    last = max(stuck, key=lambda story: story.created_at)
    for story in comments:
        if story.created_at <= last.created_at:
            continue
        if _runner_story(story, me_gid):
            continue
        if story.text.strip():
            return True
    for url in issue_urls(last.text):
        if issue_states.get(url) == "closed":
            return True
    return False
