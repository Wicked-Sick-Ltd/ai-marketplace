"""Discover projects and load the incomplete cards on their boards."""

from __future__ import annotations

import re
from dataclasses import replace

from asana_work_picker.actions import field_gids
from asana_work_picker.asana import AsanaClient, task_from_payload
from asana_work_picker.config import Config
from asana_work_picker.errors import WorkPickerError
from asana_work_picker.fields import ensure_project_fields
from asana_work_picker.model import FieldChange, Project, Selection, Task
from asana_work_picker.select import plan_cards


class Board:
    def __init__(
        self,
        projects: list[Project],
        roots: list[Task],
        edges: dict[str, tuple[str, ...]],
        names: dict[str, str],
        completed: dict[str, bool],
        field_changes: list[FieldChange],
    ) -> None:
        self.projects = projects
        self.roots = roots
        self.edges = edges
        self.names = names
        self.completed = completed
        self.field_changes = field_changes


def load_board(client: AsanaClient, config: Config, *, dry_run: bool) -> Board:
    workspace_gid = client.resolve_workspace(config.workspace, config.workspace_gid)
    projects = discover_projects(client, config, workspace_gid)
    changes: list[FieldChange] = []
    for project in projects:
        changes.extend(
            ensure_project_fields(
                client,
                workspace_gid,
                project,
                config,
                dry_run=dry_run,
            )
        )
    roots: list[Task] = []
    edges: dict[str, tuple[str, ...]] = {}
    names: dict[str, str] = {}
    completed: dict[str, bool] = {}
    seen: set[str] = set()
    loaded: dict[str, Task] = {}
    consumed: set[str] = set()
    sequence = 0
    for project in projects:
        bound = field_gids(config, client.list_project_fields(project.gid))
        sections = client.list_sections(project.gid)
        if config.sections:
            wanted = set(config.sections)
            sections = [section for section in sections if section.name in wanted]
        for section in sections:
            for gid, is_complete in client.list_section_task_gids(section.gid):
                if is_complete or gid in seen:
                    continue
                seen.add(gid)
                task, sequence = _load_tree(
                    client,
                    config,
                    gid,
                    project,
                    section.name,
                    sequence,
                    seen,
                    loaded,
                    consumed,
                    bound,
                    {item.gid for item in projects},
                    inherit=False,
                )
                roots.append(task)
    roots = [root for root in roots if root.gid not in consumed]
    matched = {project.gid for project in projects}
    descendant_cache: dict[str, tuple[str, ...]] = {}
    roots = [
        attach_ancestors(client, config, root, matched=matched, cache=descendant_cache)
        for root in roots
    ]
    _dependency_closure(client, _all_gids(roots), edges, names, completed)
    return Board(projects, roots, edges, names, completed, changes)


def discover_projects(client: AsanaClient, config: Config, workspace_gid: str) -> list[Project]:
    pattern = re.compile(config.project_name_pattern)
    found: list[Project] = []
    seen: set[str] = set()
    for project in client.list_projects(workspace_gid):
        if pattern.search(project.name) and project.gid not in seen:
            found.append(project)
            seen.add(project.gid)
    for gid in config.project_gids:
        if gid in seen:
            continue
        project = client.get_project(gid)
        found.append(project)
        seen.add(project.gid)
    if not found:
        raise WorkPickerError("no projects matched the config")
    return found


def iter_tasks(tasks: list[Task]):
    for task in tasks:
        yield task
        yield from iter_tasks(list(task.children))


def select_board(
    board: Board,
    config: Config,
    *,
    me_gid: str,
    hits: dict[str, tuple[str, ...]],
    issue_states: dict[str, str],
    completed_extra: set[str] | None = None,
    in_flight: int = 0,
) -> Selection:
    return plan_cards(
        board.roots,
        config,
        me_gid=me_gid,
        hits=hits,
        issue_states=issue_states,
        edges=board.edges,
        names=board.names,
        completed=board.completed,
        completed_extra=completed_extra,
        in_flight=in_flight,
    )


def _load_tree(
    client: AsanaClient,
    config: Config,
    gid: str,
    project: Project,
    section_name: str,
    sequence: int,
    seen: set[str],
    loaded: dict[str, Task],
    consumed: set[str],
    bound_gids: dict[str, str],
    matched: set[str],
    *,
    inherit: bool,
) -> tuple[Task, int]:
    row = client.get_task(gid)
    if inherit:
        own = _matched_membership(row, matched)
        if own is not None:
            project = Project(own[0], own[1])
            section_name = own[2]
            bound_gids = field_gids(config, client.list_project_fields(project.gid))
    deps = tuple(client.list_dependencies(gid))
    stories = tuple(client.list_stories(gid))
    children: list[Task] = []
    for child_gid, child_done in client.list_subtasks(gid):
        if child_done:
            continue
        if child_gid in loaded:
            children.append(loaded[child_gid])
            consumed.add(child_gid)
            continue
        if child_gid in seen:
            continue
        seen.add(child_gid)
        child, sequence = _load_tree(
            client,
            config,
            child_gid,
            project,
            section_name,
            sequence,
            seen,
            loaded,
            consumed,
            bound_gids,
            matched,
            inherit=True,
        )
        children.append(child)
        consumed.add(child_gid)
    sequence += 1
    task = task_from_payload(
        row,
        project_gid=project.gid,
        project_name=project.name,
        section_name=section_name,
        status_field=config.fields.status,
        worker_field=config.fields.worker,
        bot_field=config.fields.responsible_bot,
        sequence=sequence,
        children=tuple(children),
        dependencies=deps,
        stories=stories,
        bound_gids=bound_gids,
    )
    loaded[task.gid] = task
    return task, sequence


def attach_ancestors(
    client: AsanaClient,
    config: Config,
    task: Task,
    seen: set[str] | None = None,
    *,
    matched: set[str] | None = None,
    cache: dict[str, tuple[str, ...]] | None = None,
) -> Task:
    """Wrap a board card in its ancestors so their restrictions apply.

    The card keeps the project and section it was loaded from. Ancestors
    contribute holds, ownership, and dependencies; they do not replace that
    context.
    """
    seen = set(seen or ())
    matched = set(matched or ())
    cache = {} if cache is None else cache
    if task.gid in seen:
        return task
    seen.add(task.gid)
    row = client.get_task(task.gid)
    parent_gid = str((row.get("parent") or {}).get("gid") or "")
    if not parent_gid or parent_gid in seen:
        return task
    parent_row = client.get_task(parent_gid)
    project_gid, project_name, section_name = _preferred_membership(parent_row, matched)
    bound = None
    if project_gid:
        bound = field_gids(config, client.list_project_fields(project_gid))
    parent = task_from_payload(
        parent_row,
        project_gid=project_gid,
        project_name=project_name,
        section_name=section_name,
        status_field=config.fields.status,
        worker_field=config.fields.worker,
        bot_field=config.fields.responsible_bot,
        sequence=task.sequence,
        children=(task,),
        dependencies=tuple(client.list_dependencies(parent_gid)),
        stories=tuple(client.list_stories(parent_gid)),
        bound_gids=bound,
    )
    parent = replace(
        parent,
        extra_descendants=_cached_subtask_gids(client, parent_gid, cache),
    )
    return attach_ancestors(client, config, parent, seen, matched=matched, cache=cache)


def _all_subtask_gids(client: AsanaClient, gid: str, seen: set[str]) -> tuple[str, ...]:
    found: list[str] = []
    for child_gid, _done in client.list_subtasks(gid):
        if child_gid in seen:
            continue
        seen.add(child_gid)
        found.append(child_gid)
        found.extend(_all_subtask_gids(client, child_gid, seen))
    return tuple(found)


def _matched_membership(row: dict, matched: set[str]) -> tuple[str, str, str] | None:
    """Return the child's own matched-board membership, or none."""
    for item in _memberships(row):
        if item[0] in matched:
            return item
    return None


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


def _preferred_membership(row: dict, matched: set[str]) -> tuple[str, str, str]:
    found = _memberships(row)
    for item in found:
        if item[0] in matched:
            return item
    if found:
        return found[0]
    return "", "", ""


def _cached_subtask_gids(
    client: AsanaClient,
    gid: str,
    cache: dict[str, tuple[str, ...]],
) -> tuple[str, ...]:
    if gid not in cache:
        cache[gid] = _all_subtask_gids(client, gid, {gid})
    return cache[gid]


def _all_gids(tasks: list[Task]) -> list[str]:
    found: list[str] = []

    def walk(task: Task) -> None:
        found.append(task.gid)
        for child in task.children:
            walk(child)

    for task in tasks:
        walk(task)
    return found


def _dependency_closure(
    client: AsanaClient,
    roots: list[str],
    edges: dict[str, tuple[str, ...]],
    names: dict[str, str],
    completed: dict[str, bool],
    cap: int = 100,
) -> None:
    queue = list(roots)
    seen: set[str] = set()
    while queue and len(seen) < cap:
        gid = queue.pop(0)
        if gid in seen:
            continue
        seen.add(gid)
        deps = client.list_dependencies(gid)
        edges[gid] = tuple(dep.gid for dep in deps if not dep.completed)
        for dep in deps:
            names[dep.gid] = dep.name
            completed[dep.gid] = dep.completed
            if not dep.completed and dep.gid not in seen:
                queue.append(dep.gid)
