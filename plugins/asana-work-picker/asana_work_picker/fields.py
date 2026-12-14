"""Ensure Status, Worker, and Responsible bot exist. Additive only.

Existing fields and options are reused. Nothing is renamed, deleted, or
reordered, and no task values are written here.
"""

from __future__ import annotations

from asana_work_picker.config import Config
from asana_work_picker.model import CustomField, FieldChange, Project


class FieldClient:
    """The slice of the Asana client field setup needs."""

    def list_custom_fields(self, workspace_gid: str) -> list[CustomField]:
        raise NotImplementedError

    def list_project_fields(self, project_gid: str) -> list[CustomField]:
        raise NotImplementedError

    def create_enum_field(
        self, workspace_gid: str, name: str, options: tuple[str, ...]
    ) -> CustomField:
        raise NotImplementedError

    def create_text_field(self, workspace_gid: str, name: str) -> CustomField:
        raise NotImplementedError

    def add_enum_option(self, field_gid: str, name: str) -> None:
        raise NotImplementedError

    def add_field_to_project(self, project_gid: str, field_gid: str) -> None:
        raise NotImplementedError


def ensure_project_fields(
    client: FieldClient,
    workspace_gid: str,
    project: Project,
    config: Config,
    *,
    dry_run: bool,
) -> list[FieldChange]:
    """Create or attach missing fields. A second call with the same board is empty."""
    if not config.ensure_fields:
        return []
    workspace_fields = list(client.list_custom_fields(workspace_gid))
    on_project = list(client.list_project_fields(project.gid))
    changes: list[FieldChange] = []
    for subtype, name, options in _specs(config):
        current = _find(on_project, name, subtype)
        if current is not None:
            if subtype == "enum" and current.subtype != "enum":
                changes.append(
                    FieldChange(
                        action="field_not_enum",
                        field=name,
                        project=project.name,
                        subtype=current.subtype,
                    )
                )
                continue
            changes.extend(
                _missing_options(client, current, name, project.name, options, dry_run)
            )
            continue
        existing = _find(workspace_fields, name, subtype)
        if existing is not None and subtype == "enum" and existing.subtype != "enum":
            changes.append(
                FieldChange(
                    action="field_not_enum",
                    field=name,
                    project=project.name,
                    subtype=existing.subtype,
                )
            )
            continue
        if existing is not None:
            changes.append(
                FieldChange(
                    action="add_existing_field",
                    field=name,
                    project=project.name,
                    subtype=existing.subtype,
                    source="workspace",
                )
            )
            if not dry_run:
                client.add_field_to_project(project.gid, existing.gid)
            changes.extend(
                _missing_options(client, existing, name, project.name, options, dry_run)
            )
            continue
        create_options = options if subtype == "enum" else ()
        changes.append(
            FieldChange(
                action="create_field", field=name, project=project.name, subtype=subtype
            )
        )
        for option in create_options:
            changes.append(
                FieldChange(
                    action="add_option",
                    field=name,
                    project=project.name,
                    option=option,
                    source="create",
                )
            )
        if dry_run:
            continue
        if subtype == "enum":
            created = client.create_enum_field(workspace_gid, name, create_options)
        else:
            created = client.create_text_field(workspace_gid, name)
        client.add_field_to_project(project.gid, created.gid)
        workspace_fields.append(created)
        on_project.append(created)
    return changes


def _specs(config: Config) -> list[tuple[str, str, tuple[str, ...]]]:
    specs: list[tuple[str, str, tuple[str, ...]]] = [
        ("enum", config.fields.status, config.fields.status_options.ordered()),
        ("enum", config.fields.worker, (config.worker_label,)),
    ]
    if config.fields.responsible_bot_enabled:
        specs.append(("text", config.fields.responsible_bot, (config.worker_label,)))
    return specs


def _find(fields: list[CustomField], name: str, preferred: str) -> CustomField | None:
    matches = [item for item in fields if item.name == name]
    if not matches:
        return None
    preferred_matches = [item for item in matches if item.subtype == preferred]
    pool = preferred_matches or matches
    return sorted(pool, key=lambda item: item.gid)[0]


def _missing_options(
    client: FieldClient,
    field: CustomField,
    name: str,
    project: str,
    wanted: tuple[str, ...],
    dry_run: bool,
) -> list[FieldChange]:
    if field.subtype != "enum":
        return []
    present = {option.name.lower() for option in field.options}
    changes: list[FieldChange] = []
    for option in wanted:
        if option.lower() in present:
            continue
        changes.append(
            FieldChange(action="add_option", field=name, project=project, option=option)
        )
        if not dry_run:
            client.add_enum_option(field.gid, option)
        present.add(option.lower())
    return changes
