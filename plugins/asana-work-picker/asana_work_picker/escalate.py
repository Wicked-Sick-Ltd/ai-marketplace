"""Raise a question and move on. Nothing here waits for a reply."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

from asana_work_picker.config import Config
from asana_work_picker.errors import WorkPickerError
from asana_work_picker.model import Task
from asana_work_picker.textutil import one_line, redact

_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
SlackPost = Callable[[str, str], None]


@dataclass
class Escalation:
    comment: str
    links: tuple[str, ...]
    dry_run: bool
    task_gid: str = ""

    def as_dict(self) -> dict:
        return {
            "comment": self.comment,
            "links": list(self.links),
            "dry_run": self.dry_run,
            "task_gid": self.task_gid,
        }


def escalate(
    config: Config,
    task: Task,
    reason: str,
    *,
    repo: str,
    project_gid_for_waiting: str,
    priority_field_gid: str,
    dry_run: bool,
    waiting_unavailable: bool = False,
    comment_writer,
    task_writer,
    status_writer,
    github,
    slack_post: SlackPost | None,
    clock: str,
) -> Escalation:
    """Record the question on the card and any configured targets.

    ``comment_writer(task_gid, text)``, ``task_writer(project_gid, name, notes, fields)``
    and ``status_writer(task_gid, values)`` perform Asana writes. They are not
    called during a dry run.
    """
    if not reason.strip():
        raise WorkPickerError("escalation needs a reason")
    links: list[str] = []
    waiting_project = config.coordination.waiting_on_owner_project
    if waiting_project:
        if waiting_unavailable:
            links.append("waiting-on-owner project lookup failed")
        elif dry_run or not project_gid_for_waiting:
            links.append(f"waiting-on-owner project {waiting_project}")
        else:
            fields: dict[str, object] = {}
            if (
                config.coordination.priority is not None
                and priority_field_gid
                and config.coordination.priority_field
            ):
                fields[priority_field_gid] = config.coordination.priority
            try:
                created = task_writer(
                    project_gid_for_waiting,
                    one_line(f"{task.name}: {reason}", 120),
                    one_line(reason, 500),
                    fields,
                )
            except Exception:
                links.append("waiting-on-owner task failed")
                created = None
            permalink = ""
            if isinstance(created, dict):
                permalink = str(created.get("permalink_url") or created.get("gid") or "")
            if permalink:
                links.append(permalink)
    if config.coordination.github_issue:
        if not repo or not _REPO_RE.fullmatch(repo):
            links.append("github issue skipped: repo is not owner/name")
        elif dry_run:
            links.append(f"github issue on {repo}")
        else:
            try:
                url = github.create_issue(
                    repo,
                    one_line(f"{task.name}: {reason}", 120),
                    f"{one_line(reason, 400)}\n\nAsana-Task: {task.gid}",
                )
                links.append(redact(url))
            except Exception:
                links.append("github issue failed")
    env_name = config.coordination.slack_webhook_env
    if env_name:
        url = os.environ.get(env_name, "")
        if dry_run:
            links.append(f"slack via {env_name}")
        elif not url:
            links.append(f"slack skipped: {env_name} is unset")
        elif slack_post is None:
            links.append("slack skipped: no transport")
        else:
            try:
                slack_post(url, one_line(f"{task.name}: {reason}", 300))
                links.append(f"slack via {env_name}")
            except Exception:
                links.append(f"slack failed via {env_name}")
    body = _comment(config, task, reason, links, clock)
    # The stuck comment is the resume anchor, so it is written even when
    # coordination.comment is false.
    if not dry_run:
        comment_writer(task.gid, body)
    if not dry_run:
        status_writer(task.gid)
    return Escalation(comment=body, links=tuple(links), dry_run=dry_run, task_gid=task.gid)


def resolve_slack(override: SlackPost | None) -> SlackPost:
    """The CLI uses the real poster when a test did not inject one."""
    return override if override is not None else post_slack


def reuse_or_create(finder, creator, project_gid: str, name: str, notes: str, fields: dict):
    """Reuse a waiting-on-owner card with the same name instead of adding another."""
    existing = finder(project_gid, name)
    if existing:
        return {"gid": existing}
    return creator(project_gid, name, notes, fields)


def post_slack(url: str, text: str, timeout: float = 10) -> None:
    if not url.startswith("https://") or " " in url:
        raise WorkPickerError("slack webhook URL is not usable")
    raw = json.dumps({"text": one_line(text, 300)}).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=raw,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        response.read()


def _comment(config: Config, task: Task, reason: str, links: list[str], clock: str) -> str:
    del task
    link_text = "; ".join(links) if links else "no extra target"
    return "\n".join(
        [
            f"[asana-work-picker] stuck {config.worker_label} {clock}",
            f"Reason: {one_line(reason, 400)}",
            f"Links: {redact(link_text)}",
        ]
    )
