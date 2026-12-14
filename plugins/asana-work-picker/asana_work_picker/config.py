"""Load work-picker.config.yaml. The example file is the tracked shape.

The real config is gitignored. Values that look like tokens, webhook URLs,
email addresses, or secret references are rejected so a public checkout
cannot grow credentials by accident.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from asana_work_picker.errors import WorkPickerError

DEFAULT_HOLDS = (
    "finance",
    "billing",
    "trading",
    "auth",
    "cookie",
    "dns",
    "prod db",
    "infra",
)

_SECRET_RE = re.compile(
    r"(?i)("
    r"bearer\s+\S+"
    r"|ghp_[A-Za-z0-9]+"
    r"|github_pat_\S+"
    r"|sk-[A-Za-z0-9]"
    r"|xox[baprs]-[A-Za-z0-9-]+"
    r"|hooks\.slack\.com"
    r"|op://"
    r"|https?://"
    r"|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
    r")"
)
_ENV_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
_LABEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.:-]{0,80}$")


@dataclass(frozen=True)
class StatusOptions:
    todo: str = "to-do"
    in_progress: str = "in progress"
    needs_review: str = "needs review"
    stuck: str = "stuck"
    done: str = "done"

    def ordered(self) -> tuple[str, ...]:
        return (self.todo, self.in_progress, self.needs_review, self.stuck, self.done)

    def by_key(self, key: str) -> str:
        try:
            return getattr(self, key)
        except AttributeError as exc:
            raise WorkPickerError(f"unknown status {key!r}") from exc


@dataclass(frozen=True)
class FieldNames:
    status: str = "Status"
    worker: str = "Worker"
    responsible_bot: str = "Responsible bot"
    responsible_bot_enabled: bool = True
    status_options: StatusOptions = StatusOptions()


@dataclass(frozen=True)
class AdvisorConfig:
    enabled: bool = False
    server: str = ""
    tool: str = ""
    timeout_seconds: int = 60
    arguments: dict[str, str] | None = None

    def templates(self) -> dict[str, str]:
        return dict(self.arguments or {"query": "{question}"})


@dataclass(frozen=True)
class CoordinationConfig:
    comment: bool = True
    waiting_on_owner_project: str = ""
    priority_field: str = ""
    priority: int | float | None = None
    github_issue: bool = False
    slack_webhook_env: str = "SLACK_WEBHOOK_URL"


@dataclass(frozen=True)
class Config:
    workspace: str
    workspace_gid: str = ""
    project_name_pattern: str = r"^code: "
    project_gids: tuple[str, ...] = ()
    sections: tuple[str, ...] = ()
    fields: FieldNames = FieldNames()
    worker_label: str = "asana-work-picker"
    max_prs_in_flight: int = 3
    repo_allow: tuple[str, ...] = ()
    repo_deny: tuple[str, ...] = ()
    hold_title: tuple[str, ...] = DEFAULT_HOLDS
    hold_tags: tuple[str, ...] = DEFAULT_HOLDS
    hold_repos: tuple[str, ...] = DEFAULT_HOLDS
    holds_explicit: bool = False
    land_policy: str = "needs-review"
    ensure_fields: bool = True
    summary_task: str = ""
    acceptance_marker: str = "Paste everything below this line"
    advisor: AdvisorConfig = AdvisorConfig()
    coordination: CoordinationConfig = CoordinationConfig()


def load_config(path: Path) -> Config:
    if not path.is_file():
        raise WorkPickerError(
            f"config {path} is missing. Copy work-picker.config.example.yaml "
            "to work-picker.config.yaml and set the workspace name."
        )
    data = parse_yaml(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise WorkPickerError("config root must be a mapping")
    _reject_secrets(data)
    return _build(data)


def parse_yaml(text: str) -> object:
    """Parse the subset of YAML the config file uses."""
    lines: list[tuple[int, str]] = []
    for number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = raw[: len(raw) - len(raw.lstrip(" "))]
        if "\t" in indent:
            raise WorkPickerError(f"config line {number} uses a tab")
        lines.append((number, raw))
    if not lines:
        raise WorkPickerError("config is empty")
    value, index = _parse_node(lines, 0, 0)
    if index != len(lines):
        raise WorkPickerError(f"config line {lines[index][0]} is out of place")
    return value


def _indent(raw: str) -> int:
    return len(raw) - len(raw.lstrip(" "))


def _parse_node(lines: list[tuple[int, str]], index: int, indent: int) -> tuple[object, int]:
    if index >= len(lines):
        return None, index
    _number, raw = lines[index]
    if _indent(raw) < indent:
        return None, index
    if raw.strip().startswith("- "):
        return _parse_list(lines, index, _indent(raw))
    return _parse_map(lines, index, indent)


def _parse_map(lines: list[tuple[int, str]], index: int, indent: int) -> tuple[dict, int]:
    result: dict = {}
    while index < len(lines):
        number, raw = lines[index]
        current = _indent(raw)
        if current < indent:
            break
        if current > indent:
            raise WorkPickerError(f"config line {number} is indented too far")
        stripped = raw.strip()
        if stripped.startswith("- "):
            raise WorkPickerError(f"config line {number} is a list item inside a mapping")
        key, rest = _split_key(stripped, number)
        if key in result:
            raise WorkPickerError(f"config key {key!r} is repeated")
        if rest in ("", "|", ">"):
            if index + 1 < len(lines) and _indent(lines[index + 1][1]) > current:
                child_indent = _indent(lines[index + 1][1])
                value, index = _parse_node(lines, index + 1, child_indent)
            else:
                value = None
                index += 1
        elif rest == "[]":
            value = []
            index += 1
        elif rest == "{}":
            value = {}
            index += 1
        else:
            value = _scalar(rest, number)
            index += 1
        result[key] = value
    return result, index


def _parse_list(lines: list[tuple[int, str]], index: int, indent: int) -> tuple[list, int]:
    items: list = []
    while index < len(lines):
        number, raw = lines[index]
        if _indent(raw) != indent or not raw.strip().startswith("- "):
            break
        item = raw.strip()[2:]
        if item == "":
            if index + 1 >= len(lines) or _indent(lines[index + 1][1]) <= indent:
                items.append(None)
                index += 1
                continue
            value, index = _parse_node(lines, index + 1, _indent(lines[index + 1][1]))
            items.append(value)
            continue
        items.append(_scalar(item, number))
        index += 1
    return items, index


def _split_key(stripped: str, number: int) -> tuple[str, str]:
    if ":" not in stripped:
        raise WorkPickerError(f"config line {number} has no key")
    key, rest = stripped.split(":", 1)
    key = key.strip()
    if not key or any(ch.isspace() for ch in key):
        raise WorkPickerError(f"config line {number} has an invalid key")
    return key, _strip_comment(rest.strip())


def _strip_comment(text: str) -> str:
    if not text or text[0] in ("'", '"'):
        return text
    if " #" in text:
        return text.split(" #", 1)[0].rstrip()
    return text


def _scalar(text: str, number: int) -> object:
    text = _strip_comment(text)
    if text in ("", "null", "~", "Null", "NULL"):
        return None
    if text in ("true", "True", "TRUE"):
        return True
    if text in ("false", "False", "FALSE"):
        return False
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        body = text[1:-1]
        if text[0] == '"':
            body = (
                body.replace(r"\"", '"')
                .replace(r"\n", "\n")
                .replace(r"\\", "\\")
            )
        return body
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+\.\d+", text):
        return float(text)
    if text.startswith(("{", "[", ">", "|")):
        raise WorkPickerError(f"config line {number} uses unsupported YAML")
    return text


def _reject_secrets(value: object, path: str = "") -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            _reject_secrets(key, path)
            _reject_secrets(item, f"{path}.{key}" if path else str(key))
        return
    if isinstance(value, list):
        for item in value:
            _reject_secrets(item, path)
        return
    if isinstance(value, str) and _SECRET_RE.search(value):
        raise WorkPickerError(f"config {path or 'value'} looks like a secret or address")


def _build(data: dict) -> Config:
    workspace = data.get("workspace")
    if not isinstance(workspace, str) or not workspace.strip():
        raise WorkPickerError("config workspace must be a name")
    workspace_gid = _optional_str(data.get("workspace_gid"), "workspace_gid")
    if workspace_gid and not workspace_gid.isdigit():
        raise WorkPickerError("config workspace_gid must be digits when set")
    pattern = data.get("project_name_pattern", r"^code: ")
    if not isinstance(pattern, str) or not pattern:
        raise WorkPickerError("config project_name_pattern must be a regex string")
    try:
        re.compile(pattern)
    except re.error as exc:
        raise WorkPickerError("config project_name_pattern is not a valid regex") from exc
    fields = _fields(data.get("fields") or {})
    worker = data.get("worker_label", "asana-work-picker")
    if not isinstance(worker, str) or not _LABEL_RE.fullmatch(worker):
        raise WorkPickerError("config worker_label must be a short label")
    max_in_flight = data.get("max_prs_in_flight", 3)
    if not isinstance(max_in_flight, int) or isinstance(max_in_flight, bool) or max_in_flight < 1:
        raise WorkPickerError("config max_prs_in_flight must be an integer >= 1")
    repos = data.get("repos") or {}
    if not isinstance(repos, dict):
        raise WorkPickerError("config repos must be a mapping")
    holds_explicit = "holds" in data
    holds = data.get("holds")
    if holds is None:
        hold_title = hold_tags = hold_repos = DEFAULT_HOLDS
    else:
        if not isinstance(holds, dict):
            raise WorkPickerError("config holds must be a mapping")
        hold_title = _str_tuple(holds.get("title") or [])
        hold_tags = _str_tuple(holds.get("tags") or [])
        hold_repos = _str_tuple(holds.get("repos") or [])
    land = data.get("land_policy", "needs-review")
    if land not in ("needs-review", "merge"):
        raise WorkPickerError("config land_policy must be needs-review or merge")
    ensure = data.get("ensure_fields", True)
    if not isinstance(ensure, bool):
        raise WorkPickerError("config ensure_fields must be true or false")
    return Config(
        workspace=workspace.strip(),
        workspace_gid=workspace_gid,
        project_name_pattern=pattern,
        project_gids=_str_tuple(data.get("project_gids") or []),
        sections=_str_tuple(data.get("sections") or []),
        fields=fields,
        worker_label=worker,
        max_prs_in_flight=max_in_flight,
        repo_allow=_str_tuple(repos.get("allow") or []),
        repo_deny=_str_tuple(repos.get("deny") or []),
        hold_title=hold_title,
        hold_tags=hold_tags,
        hold_repos=hold_repos,
        holds_explicit=holds_explicit,
        land_policy=land,
        ensure_fields=ensure,
        summary_task=_optional_str(data.get("summary_task"), "summary_task"),
        acceptance_marker=_marker(data.get("acceptance_marker", "Paste everything below this line")),
        advisor=_advisor(data.get("advisor") or {}),
        coordination=_coordination(data.get("coordination") or {}),
    )


def _fields(data: object) -> FieldNames:
    if data is None:
        return FieldNames()
    if not isinstance(data, dict):
        raise WorkPickerError("config fields must be a mapping")
    status = data.get("status") or {}
    worker = data.get("worker") or {}
    bot = data.get("responsible_bot") or {}
    if not isinstance(status, dict) or not isinstance(worker, dict) or not isinstance(bot, dict):
        raise WorkPickerError("config field entries must be mappings")
    options = status.get("options") or {}
    if not isinstance(options, dict):
        raise WorkPickerError("config fields.status.options must be a mapping")
    current = StatusOptions()
    values = {}
    for key in ("todo", "in_progress", "needs_review", "stuck", "done"):
        raw = options.get(key, getattr(current, key))
        if not isinstance(raw, str) or not raw.strip():
            raise WorkPickerError(f"config status option {key} must be a name")
        values[key] = raw.strip()
    enabled = bot.get("enabled", True)
    if not isinstance(enabled, bool):
        raise WorkPickerError("config responsible_bot.enabled must be true or false")
    return FieldNames(
        status=_name(status.get("name", "Status"), "status"),
        worker=_name(worker.get("name", "Worker"), "worker"),
        responsible_bot=_name(bot.get("name", "Responsible bot"), "responsible_bot"),
        responsible_bot_enabled=enabled,
        status_options=StatusOptions(**values),
    )


def _advisor(data: object) -> AdvisorConfig:
    if not isinstance(data, dict):
        raise WorkPickerError("config advisor must be a mapping")
    enabled = data.get("enabled", False)
    if not isinstance(enabled, bool):
        raise WorkPickerError("config advisor.enabled must be true or false")
    server = _optional_str(data.get("server"), "advisor.server")
    tool = _optional_str(data.get("tool"), "advisor.tool")
    timeout = data.get("timeout_seconds", 60)
    if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout < 1:
        raise WorkPickerError("config advisor.timeout_seconds must be an integer >= 1")
    arguments = data.get("arguments") or {"query": "{question}"}
    if not isinstance(arguments, dict) or not arguments:
        raise WorkPickerError("config advisor.arguments must be a mapping of strings")
    clean: dict[str, str] = {}
    for key, value in arguments.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise WorkPickerError("config advisor.arguments values must be strings")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,40}", key):
            raise WorkPickerError("config advisor argument name is invalid")
        clean[key] = value
    if enabled and (not server or not tool):
        raise WorkPickerError("config advisor.server and advisor.tool are required when advisor is enabled")
    for label, value in (("server", server), ("tool", tool)):
        if value and not re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}", value):
            raise WorkPickerError(f"config advisor.{label} must be a tool name, not an address")
    return AdvisorConfig(
        enabled=enabled,
        server=server,
        tool=tool,
        timeout_seconds=timeout,
        arguments=clean,
    )


def _coordination(data: object) -> CoordinationConfig:
    if not isinstance(data, dict):
        raise WorkPickerError("config coordination must be a mapping")
    comment = data.get("comment", True)
    github_issue = data.get("github_issue", False)
    if not isinstance(comment, bool) or not isinstance(github_issue, bool):
        raise WorkPickerError("config coordination flags must be true or false")
    priority = data.get("priority", None)
    if priority is not None and (
        isinstance(priority, bool) or not isinstance(priority, (int, float))
    ):
        raise WorkPickerError("config coordination.priority must be a number when set")
    if "slack_webhook_env" in data:
        env_name = _optional_str(data.get("slack_webhook_env"), "slack_webhook_env")
    else:
        env_name = "SLACK_WEBHOOK_URL"
    if env_name and not _ENV_NAME_RE.fullmatch(env_name):
        raise WorkPickerError("config slack_webhook_env must be an environment variable name")
    return CoordinationConfig(
        comment=comment,
        waiting_on_owner_project=_optional_str(
            data.get("waiting_on_owner_project"), "waiting_on_owner_project"
        ),
        priority_field=_optional_str(data.get("priority_field"), "priority_field"),
        priority=priority,
        github_issue=github_issue,
        slack_webhook_env=env_name,
    )


def _str_tuple(value: object) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise WorkPickerError("config list value must be a list of strings")
    items = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise WorkPickerError("config list values must be non-empty strings")
        items.append(item.strip())
    return tuple(items)


def _optional_str(value: object, label: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise WorkPickerError(f"config {label} must be a string")
    return value.strip()


def _name(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise WorkPickerError(f"config fields.{label}.name must be a string")
    return value.strip()


def _marker(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise WorkPickerError("config acceptance_marker must be a string")
    return value
