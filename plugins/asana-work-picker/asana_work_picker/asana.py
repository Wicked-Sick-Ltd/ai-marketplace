"""Asana REST client. The token stays in the Authorization header.

It is never placed on a URL, in a request body, or in an error string.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable, Optional, Tuple

from asana_work_picker.errors import WorkPickerError
from asana_work_picker.model import (
    CustomField,
    Dep,
    EnumOption,
    Project,
    Section,
    Story,
    Task,
)

API_ROOT = "https://app.asana.com/api/1.0"
Transport = Callable[[str, str, dict, Optional[bytes]], Tuple[int, bytes]]

_TASK_FIELDS = ",".join(
    [
        "name",
        "notes",
        "completed",
        "permalink_url",
        "assignee.gid",
        "tags.name",
        "parent.gid",
        "custom_fields.name",
        "custom_fields.display_value",
        "custom_fields.resource_subtype",
        "custom_fields.gid",
        "custom_fields.enum_value.name",
        "custom_fields.text_value",
        "memberships.project.gid",
        "memberships.project.name",
        "memberships.section.name",
    ]
)


def require_token() -> str:
    token = os.environ.get("ASANA_ACCESS_TOKEN", "")
    if not token.strip() or token != token.strip() or any(ch.isspace() for ch in token):
        raise WorkPickerError("ASANA_ACCESS_TOKEN is not set")
    return token


def scrub_env(source: dict[str, str] | None = None, extra: tuple[str, ...] = ()) -> dict[str, str]:
    """Environment for child processes that must not see Asana or webhook secrets."""
    env = dict(source or os.environ)
    hidden = {name for name in extra if name}
    for key in list(env):
        if key == "ASANA_ACCESS_TOKEN" or key in hidden or "SLACK" in key or "WEBHOOK" in key:
            env.pop(key, None)
    return env


class AsanaClient:
    def __init__(
        self,
        token: str,
        *,
        transport: Transport | None = None,
        base: str = API_ROOT,
        timeout: float = 30,
    ) -> None:
        if not token or any(ch.isspace() for ch in token):
            raise WorkPickerError("ASANA_ACCESS_TOKEN is not set")
        self._token = token
        self._base = base.rstrip("/")
        self._timeout = timeout
        self._transport = transport or self._urllib

    def __repr__(self) -> str:
        return "AsanaClient(token=set)"

    def me(self) -> str:
        payload = self._get("/users/me", {"opt_fields": "gid"})
        return str(payload["gid"])

    def resolve_workspace(self, name: str, gid: str = "") -> str:
        if gid:
            self._get(f"/workspaces/{gid}", {"opt_fields": "gid,name"})
            return gid
        workspaces = self._get_list("/workspaces", {"opt_fields": "gid,name", "limit": "100"})
        matches = [item for item in workspaces if item.get("name") == name]
        if len(matches) != 1:
            raise WorkPickerError("workspace name did not match one workspace")
        return str(matches[0]["gid"])

    def list_projects(self, workspace_gid: str) -> list[Project]:
        rows = self._get_list(
            f"/workspaces/{workspace_gid}/projects",
            {"opt_fields": "name,archived,gid", "limit": "100", "archived": "false"},
        )
        return [
            Project(gid=str(row["gid"]), name=str(row.get("name") or ""), archived=bool(row.get("archived")))
            for row in rows
            if not row.get("archived")
        ]

    def get_project(self, gid: str) -> Project:
        row = self._get(f"/projects/{gid}", {"opt_fields": "name,archived,gid"})
        return Project(
            gid=str(row["gid"]),
            name=str(row.get("name") or ""),
            archived=bool(row.get("archived")),
        )

    def list_sections(self, project_gid: str) -> list[Section]:
        rows = self._get_list(
            f"/projects/{project_gid}/sections",
            {"opt_fields": "name,gid", "limit": "100"},
        )
        return [Section(gid=str(row["gid"]), name=str(row.get("name") or "")) for row in rows]

    def list_section_task_gids(self, section_gid: str) -> list[tuple[str, bool]]:
        rows = self._get_list(
            f"/sections/{section_gid}/tasks",
            {"opt_fields": "gid,completed", "limit": "100"},
        )
        return [(str(row["gid"]), bool(row.get("completed"))) for row in rows]

    def get_task(self, gid: str) -> dict:
        return self._get(f"/tasks/{gid}", {"opt_fields": _TASK_FIELDS})

    def list_subtasks(self, gid: str) -> list[tuple[str, bool]]:
        rows = self._get_list(
            f"/tasks/{gid}/subtasks",
            {"opt_fields": "gid,completed,name", "limit": "100"},
        )
        return [(str(row["gid"]), bool(row.get("completed"))) for row in rows]

    def list_dependencies(self, gid: str) -> list[Dep]:
        rows = self._get_list(
            f"/tasks/{gid}/dependencies",
            {"opt_fields": "gid,name,completed", "limit": "100"},
        )
        return [
            Dep(
                gid=str(row["gid"]),
                name=str(row.get("name") or ""),
                completed=bool(row.get("completed")),
            )
            for row in rows
        ]

    def list_stories(self, gid: str) -> list[Story]:
        rows = self._get_list(
            f"/tasks/{gid}/stories",
            {"opt_fields": "gid,created_at,text,resource_subtype,created_by.gid", "limit": "100"},
        )
        return [
            Story(
                gid=str(row.get("gid") or ""),
                created_at=str(row.get("created_at") or ""),
                text=str(row.get("text") or ""),
                subtype=str(row.get("resource_subtype") or ""),
                created_by_gid=str((row.get("created_by") or {}).get("gid") or ""),
            )
            for row in rows
        ]

    def list_custom_fields(self, workspace_gid: str) -> list[CustomField]:
        rows = self._get_list(
            f"/workspaces/{workspace_gid}/custom_fields",
            {
                "opt_fields": "name,resource_subtype,gid,enum_options,enum_options.name,enum_options.gid",
                "limit": "100",
            },
        )
        return [_field(row) for row in rows]

    def list_project_fields(self, project_gid: str) -> list[CustomField]:
        rows = self._get_list(
            f"/projects/{project_gid}/custom_field_settings",
            {
                "opt_fields": ",".join(
                    [
                        "custom_field.gid",
                        "custom_field.name",
                        "custom_field.resource_subtype",
                        "custom_field.enum_options",
                        "custom_field.enum_options.name",
                        "custom_field.enum_options.gid",
                    ]
                ),
                "limit": "100",
            },
        )
        fields = []
        for row in rows:
            custom = row.get("custom_field") or {}
            if custom.get("gid"):
                fields.append(_field(custom))
        return fields

    def create_enum_field(
        self, workspace_gid: str, name: str, options: tuple[str, ...]
    ) -> CustomField:
        payload = self._write(
            "POST",
            "/custom_fields",
            {
                "data": {
                    "workspace": workspace_gid,
                    "name": name,
                    "resource_subtype": "enum",
                    "enum_options": [{"name": option} for option in options],
                }
            },
        )
        return _field(payload)

    def create_text_field(self, workspace_gid: str, name: str) -> CustomField:
        payload = self._write(
            "POST",
            "/custom_fields",
            {
                "data": {
                    "workspace": workspace_gid,
                    "name": name,
                    "resource_subtype": "text",
                }
            },
        )
        return _field(payload)

    def add_enum_option(self, field_gid: str, name: str) -> None:
        self._write(
            "POST",
            f"/custom_fields/{field_gid}/enum_options",
            {"data": {"name": name, "enabled": True}},
        )

    def add_field_to_project(self, project_gid: str, field_gid: str) -> None:
        self._write(
            "POST",
            f"/projects/{project_gid}/addCustomFieldSetting",
            {"data": {"custom_field": field_gid}},
        )

    def update_custom_fields(self, task_gid: str, values: dict[str, object]) -> None:
        self.update_task(task_gid, custom_fields=values)

    def update_task(
        self,
        task_gid: str,
        custom_fields: dict[str, object] | None = None,
        completed: bool | None = None,
    ) -> None:
        data: dict[str, object] = {}
        if custom_fields is not None:
            data["custom_fields"] = custom_fields
        if completed is not None:
            data["completed"] = completed
        if data:
            self._write("PUT", f"/tasks/{task_gid}", {"data": data})

    def add_comment(self, task_gid: str, text: str) -> None:
        self._write("POST", f"/tasks/{task_gid}/stories", {"data": {"text": text}})

    def create_task(
        self,
        project_gid: str,
        name: str,
        notes: str,
        custom_fields: dict[str, object] | None = None,
    ) -> dict:
        body: dict[str, object] = {
            "name": name,
            "notes": notes,
            "projects": [project_gid],
        }
        if custom_fields:
            body["custom_fields"] = custom_fields
        return self._write("POST", "/tasks", {"data": body})

    def find_task_by_name(self, project_gid: str, name: str) -> str:
        matches = self._tasks_named(project_gid, name)
        if len(matches) != 1:
            raise WorkPickerError("summary task name did not match one card")
        return str(matches[0]["gid"])

    def task_gid_named(self, project_gid: str, name: str) -> str:
        matches = self._tasks_named(project_gid, name)
        if not matches:
            return ""
        return str(matches[0]["gid"])

    def _tasks_named(self, project_gid: str, name: str) -> list[dict]:
        rows = self._get_list(
            f"/projects/{project_gid}/tasks",
            {"opt_fields": "name,gid", "limit": "100"},
        )
        return [row for row in rows if row.get("name") == name]

    def _get(self, path: str, query: dict[str, str]) -> dict:
        payload = self._request("GET", path, query, None)
        data = payload.get("data")
        if not isinstance(data, dict):
            raise WorkPickerError("Asana response was missing an object")
        return data

    def _get_list(self, path: str, query: dict[str, str]) -> list[dict]:
        rows: list[dict] = []
        params = dict(query)
        while True:
            payload = self._request("GET", path, params, None)
            data = payload.get("data")
            if not isinstance(data, list):
                raise WorkPickerError("Asana response was missing a list")
            rows.extend(item for item in data if isinstance(item, dict))
            offset = (payload.get("next_page") or {}).get("offset")
            if not offset:
                return rows
            params["offset"] = str(offset)

    def _write(self, method: str, path: str, body: dict) -> dict:
        payload = self._request(method, path, None, body)
        data = payload.get("data")
        if isinstance(data, dict):
            return data
        return {}

    def _request(
        self,
        method: str,
        path: str,
        query: dict[str, str] | None,
        body: dict | None,
    ) -> dict:
        if self._token and self._token in path:
            raise WorkPickerError("refusing to put the access token on a URL")
        url = self._base + path
        if query:
            url = url + "?" + urllib.parse.urlencode(query)
        if self._token and self._token in url:
            raise WorkPickerError("refusing to put the access token on a URL")
        raw = None
        if body is not None:
            raw = json.dumps(body).encode("utf-8")
            if self._token.encode("utf-8") in raw:
                raise WorkPickerError("refusing to put the access token in a request body")
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        status, payload = self._transport(method, url, headers, raw)
        text = payload.decode("utf-8", errors="replace")
        if status < 200 or status >= 300:
            raise WorkPickerError(f"Asana request failed with status {status}")
        try:
            parsed = json.loads(text) if text else {}
        except json.JSONDecodeError as exc:
            raise WorkPickerError("Asana response was not JSON") from exc
        if not isinstance(parsed, dict):
            raise WorkPickerError("Asana response was not an object")
        return parsed

    def _urllib(
        self,
        method: str,
        url: str,
        headers: dict[str, str],
        body: bytes | None,
    ) -> tuple[int, bytes]:
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        opener = urllib.request.build_opener(_NoRedirect())
        try:
            with opener.open(request, timeout=self._timeout) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read()
            return exc.code, detail
        except urllib.error.URLError as exc:
            raise WorkPickerError("Asana request failed") from exc


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


def _field(row: dict) -> CustomField:
    options = []
    for option in row.get("enum_options") or []:
        if isinstance(option, dict) and option.get("gid") and option.get("name"):
            options.append(EnumOption(gid=str(option["gid"]), name=str(option["name"])))
    return CustomField(
        gid=str(row.get("gid") or ""),
        name=str(row.get("name") or ""),
        subtype=str(row.get("resource_subtype") or ""),
        options=tuple(options),
    )


def task_from_payload(
    row: dict,
    *,
    project_gid: str,
    project_name: str,
    section_name: str,
    status_field: str,
    worker_field: str,
    bot_field: str,
    sequence: int,
    children: tuple[Task, ...] = (),
    dependencies: tuple[Dep, ...] = (),
    stories: tuple[Story, ...] = (),
    bound_gids: Optional[dict] = None,
) -> Task:
    status_name = None
    worker_name = None
    responsible = None
    for custom in row.get("custom_fields") or []:
        if not isinstance(custom, dict):
            continue
        name = str(custom.get("name") or "")
        if bound_gids is not None and str(custom.get("gid") or "") != bound_gids.get(name, ""):
            continue
        if name == status_field:
            enum_value = custom.get("enum_value") or {}
            if isinstance(enum_value, dict) and enum_value.get("name"):
                status_name = str(enum_value["name"])
            elif custom.get("display_value"):
                status_name = str(custom["display_value"])
        elif name == worker_field:
            enum_value = custom.get("enum_value") or {}
            if isinstance(enum_value, dict) and enum_value.get("name"):
                worker_name = str(enum_value["name"])
        elif name == bot_field:
            if custom.get("text_value"):
                responsible = str(custom["text_value"])
            elif custom.get("display_value"):
                responsible = str(custom["display_value"])
    assignee = row.get("assignee") or {}
    tags = tuple(
        str(tag.get("name"))
        for tag in (row.get("tags") or [])
        if isinstance(tag, dict) and tag.get("name")
    )
    return Task(
        gid=str(row.get("gid") or ""),
        name=str(row.get("name") or ""),
        notes=str(row.get("notes") or ""),
        completed=bool(row.get("completed")),
        assignee_gid=str(assignee.get("gid")) if isinstance(assignee, dict) and assignee.get("gid") else None,
        status_name=status_name,
        worker_name=worker_name,
        responsible_bot=responsible,
        tags=tags,
        children=children,
        dependencies=dependencies,
        stories=stories,
        project_gid=project_gid,
        project_name=project_name,
        section_name=section_name,
        permalink=str(row.get("permalink_url") or ""),
        sequence=sequence,
    )
