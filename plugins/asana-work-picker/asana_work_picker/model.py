"""Records shared by the selector, the Asana client, and the CLI."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Story:
    gid: str
    created_at: str
    text: str
    subtype: str = "comment"
    created_by_gid: str = ""


@dataclass(frozen=True)
class Dep:
    gid: str
    name: str
    completed: bool


@dataclass(frozen=True)
class EnumOption:
    gid: str
    name: str


@dataclass(frozen=True)
class CustomField:
    gid: str
    name: str
    subtype: str
    options: tuple[EnumOption, ...] = ()


@dataclass(frozen=True)
class Project:
    gid: str
    name: str
    archived: bool = False


@dataclass(frozen=True)
class Section:
    gid: str
    name: str


@dataclass(frozen=True)
class Task:
    gid: str
    name: str
    notes: str = ""
    completed: bool = False
    assignee_gid: str | None = None
    status_name: str | None = None
    worker_name: str | None = None
    responsible_bot: str | None = None
    tags: tuple[str, ...] = ()
    children: tuple[Task, ...] = ()
    dependencies: tuple[Dep, ...] = ()
    stories: tuple[Story, ...] = ()
    # Subtask ids used only to filter inherited dependencies. They are not picks.
    extra_descendants: tuple[str, ...] = ()
    project_gid: str = ""
    project_name: str = ""
    section_name: str = ""
    permalink: str = ""
    sequence: int = 0


@dataclass
class FieldChange:
    action: str
    field: str
    project: str
    subtype: str = ""
    option: str = ""
    source: str = ""

    def as_dict(self) -> dict[str, str]:
        data = {
            "action": self.action,
            "field": self.field,
            "project": self.project,
        }
        if self.subtype:
            data["subtype"] = self.subtype
        if self.option:
            data["option"] = self.option
        if self.source:
            data["source"] = self.source
        return data


@dataclass
class Selection:
    picks: list[Task] = field(default_factory=list)
    deferred_ready: list[Task] = field(default_factory=list)
    later_waves: list[list[Task]] = field(default_factory=list)
    blocked: list[tuple[Task, tuple[str, ...]]] = field(default_factory=list)
    cycles: list[tuple[str, ...]] = field(default_factory=list)
    skipped: list[tuple[Task, str]] = field(default_factory=list)
    resumes: list[Task] = field(default_factory=list)
