"""Optional advisor call. The reply is guidance, never authorisation."""

from __future__ import annotations

import threading
from dataclasses import dataclass

from asana_work_picker.config import AdvisorConfig, Config
from asana_work_picker.model import Task
from asana_work_picker.textutil import one_line, repo_hints


class AdvisorClient:
    """Host MCP (or a test double) that performs one tool call."""

    def call_tool(self, server: str, tool: str, arguments: dict[str, str]) -> object:
        raise NotImplementedError


@dataclass(frozen=True)
class AdvisorResult:
    status: str
    question: str = ""
    gist: str = ""
    server: str = ""
    tool: str = ""
    arguments: dict[str, str] | None = None

    def as_dict(self) -> dict:
        return {
            "status": self.status,
            "question": self.question,
            "gist": self.gist,
            "server": self.server,
            "tool": self.tool,
            "arguments": self.arguments or {},
        }


def render_call(config: Config, question: str, task: Task) -> dict:
    spec = config.advisor
    arguments = render_arguments(spec, question, task, config.worker_label)
    return {
        "server": spec.server,
        "tool": spec.tool,
        "arguments": arguments,
        "timeout_seconds": spec.timeout_seconds,
    }


def render_arguments(
    spec: AdvisorConfig,
    question: str,
    task: Task,
    worker_label: str,
) -> dict[str, str]:
    values = {
        "question": one_line(question, 500),
        "card_gid": task.gid,
        "card_title": one_line(task.name, 200),
        "project_name": one_line(task.project_name, 200),
        "worker_label": worker_label,
    }
    rendered = {}
    for key, template in spec.templates().items():
        try:
            rendered[key] = template.format(**values)
        except KeyError as exc:
            raise ValueError(f"advisor argument {key!r} uses an unknown placeholder") from exc
    return rendered


def consult(
    config: Config,
    question: str,
    task: Task,
    client: AdvisorClient | None,
    *,
    dry_run: bool = False,
) -> AdvisorResult:
    spec = config.advisor
    call = render_call(config, question, task) if spec.server or spec.tool or spec.enabled else {
        "server": "",
        "tool": "",
        "arguments": {},
        "timeout_seconds": spec.timeout_seconds,
    }
    if not spec.enabled or not spec.server or not spec.tool:
        return AdvisorResult(status="unconfigured", question=one_line(question))
    if dry_run:
        return AdvisorResult(
            status="dry_run",
            question=one_line(question),
            server=spec.server,
            tool=spec.tool,
            arguments=call["arguments"],
        )
    if client is None:
        return AdvisorResult(
            status="no_transport",
            question=one_line(question),
            server=spec.server,
            tool=spec.tool,
            arguments=call["arguments"],
        )
    box: dict[str, object] = {}

    def run() -> None:
        try:
            box["raw"] = client.call_tool(spec.server, spec.tool, call["arguments"])
        except Exception as exc:
            box["error"] = exc

    worker = threading.Thread(target=run, name="asana-work-picker-advisor", daemon=True)
    worker.start()
    worker.join(spec.timeout_seconds)
    if worker.is_alive():
        return AdvisorResult(
            status="timeout",
            question=one_line(question),
            server=spec.server,
            tool=spec.tool,
        )
    if "error" in box:
        return AdvisorResult(
            status="error",
            question=one_line(question),
            server=spec.server,
            tool=spec.tool,
        )
    raw = box.get("raw")
    return AdvisorResult(
        status="ok",
        question=one_line(question),
        gist=gist_from(raw),
        server=spec.server,
        tool=spec.tool,
    )


def gist_from(payload: object) -> str:
    text = _gist_text(payload)
    return one_line(text) if text else ""


def _gist_text(payload: object) -> str:
    """First text in a string, a known field, or an MCP content block.

    Anything else stays empty. Stringifying a structured reply would keep
    later lines and the payload shape in the recorded gist.
    """
    if isinstance(payload, str):
        return payload
    if isinstance(payload, list):
        for item in payload:
            found = _gist_text(item)
            if found.strip():
                return found
        return ""
    if isinstance(payload, dict):
        for key in ("gist", "summary", "answer", "text", "result"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value
        content = payload.get("content")
        if content is not None:
            found = _gist_text(content)
            if found.strip():
                return found
    return ""


def ambiguity_question(task: Task, assessment: dict) -> str:
    parts = [f"Card {one_line(task.name, 120)} is unclear."]
    acceptance = assessment.get("acceptance")
    if acceptance != "clear":
        parts.append("Acceptance criteria are not clear.")
    if assessment.get("design_choice"):
        parts.append("A design choice is unresolved.")
    if assessment.get("risk") == "high":
        parts.append("The change looks risky.")
    return " ".join(parts)


def score_assessment(task: Task, assessment: dict, config: Config) -> str:
    """Return fixable, unclear, or out-of-scope. Holds and repo policy win."""
    from asana_work_picker.select import card_scope_block, target_repo_block

    if card_scope_block(task, config):
        return "out-of-scope"
    if assessment.get("in_scope") is False:
        return "out-of-scope"
    repo = assessment.get("repo") or ""
    if not isinstance(repo, str):
        repo = ""
    if target_repo_block(config, repo):
        return "out-of-scope"
    # An allow-list with no repository on the card or in the assessment is
    # not a permit. The runner has to name a repo before this can be a claim.
    if config.repo_allow and not repo.strip() and not repo_hints(task.notes, task.name):
        return "unclear"
    acceptance = assessment.get("acceptance")
    if acceptance not in ("clear", "unclear", "missing"):
        acceptance = _infer_acceptance(task, config)
    risky = assessment.get("risk") == "high" or assessment.get("design_choice") is True
    if acceptance != "clear" or risky:
        return "unclear"
    return "fixable"


def _infer_acceptance(task: Task, config: Config) -> str:
    marker = config.acceptance_marker
    notes = task.notes or ""
    if marker and marker in notes:
        tail = notes.split(marker, 1)[1].strip()
        if tail:
            return "clear"
    return "unclear"


def decide_action(score: str, advice: AdvisorResult) -> str:
    """Map a score plus advisor result to the next helper command.

    ``agent_decides`` means advice arrived and the runner still has to choose.
    Advice cannot turn an out-of-scope card into a claim.
    """
    if score == "out-of-scope":
        return "skip"
    if score == "fixable":
        return "claim"
    if advice.status == "no_transport":
        return "consult_advisor"
    if advice.status in ("unconfigured", "timeout", "error"):
        return "escalate"
    return "agent_decides"
