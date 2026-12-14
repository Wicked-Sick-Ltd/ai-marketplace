"""Claim, status, and unclaim writes. Field creation stays in fields.py."""

from __future__ import annotations

from asana_work_picker.config import Config
from asana_work_picker.errors import WorkPickerError
from asana_work_picker.fields import _find
from asana_work_picker.model import CustomField
from asana_work_picker.textutil import one_line


def option_gid(field: CustomField, name: str) -> str:
    for option in field.options:
        if option.name.lower() == name.lower():
            return option.gid
    raise WorkPickerError(f"{field.name} is missing option {name}")


def require_field(fields: list[CustomField], name: str, subtype: str) -> CustomField:
    matches = [item for item in fields if item.name == name and item.subtype == subtype]
    if not matches:
        matches = [item for item in fields if item.name == name]
    if not matches:
        raise WorkPickerError(
            f"{name} is not on this project. Run ensure-fields, or set the field up before claiming."
        )
    if subtype and matches[0].subtype not in (subtype, ""):
        # Prefer an exact subtype when several fields share a name.
        typed = [item for item in matches if item.subtype == subtype]
        if typed:
            return sorted(typed, key=lambda item: item.gid)[0]
    return sorted(matches, key=lambda item: item.gid)[0]


def claim_values(config: Config, fields: list[CustomField]) -> dict[str, object]:
    status = require_field(fields, config.fields.status, "enum")
    worker = require_field(fields, config.fields.worker, "enum")
    values: dict[str, object] = {
        status.gid: option_gid(status, config.fields.status_options.in_progress),
        worker.gid: option_gid(worker, config.worker_label),
    }
    if config.fields.responsible_bot_enabled:
        bot = _optional_field(fields, config.fields.responsible_bot)
        if bot is not None and bot.subtype == "enum":
            values[bot.gid] = option_gid(bot, config.worker_label)
        elif bot is not None:
            values[bot.gid] = config.worker_label
    return values


def status_values(config: Config, fields: list[CustomField], key: str) -> dict[str, object]:
    status = require_field(fields, config.fields.status, "enum")
    return {status.gid: option_gid(status, config.fields.status_options.by_key(key))}


def stuck_values(config: Config, fields: list[CustomField]) -> dict[str, object]:
    values = status_values(config, fields, "stuck")
    worker = require_field(fields, config.fields.worker, "enum")
    values[worker.gid] = option_gid(worker, config.worker_label)
    return values


def unclaim_values(
    config: Config,
    fields: list[CustomField],
    *,
    current_bot: str | None,
) -> dict[str, object]:
    status = require_field(fields, config.fields.status, "enum")
    worker = require_field(fields, config.fields.worker, "enum")
    values: dict[str, object] = {
        status.gid: option_gid(status, config.fields.status_options.todo),
        worker.gid: None,
    }
    if config.fields.responsible_bot_enabled and current_bot == config.worker_label:
        bot = _optional_field(fields, config.fields.responsible_bot)
        if bot is not None:
            values[bot.gid] = None
    return values


def claim_comment(config: Config, clock: str) -> str:
    return f"[asana-work-picker] claimed by {config.worker_label} at {clock}"


def status_comment(config: Config, key: str, clock: str, pr_url: str = "") -> str:
    label = config.fields.status_options.by_key(key)
    line = f"[asana-work-picker] {label} by {config.worker_label} at {clock}"
    if pr_url:
        line += f"\nPR: {one_line(pr_url, 300)}"
    return line


def unclaim_comment(config: Config, clock: str, reason: str) -> str:
    return "\n".join(
        [
            f"[asana-work-picker] unclaimed by {config.worker_label} at {clock}",
            f"Reason: {one_line(reason, 400)}",
        ]
    )


def advice_comment(config: Config, clock: str, question: str, gist: str) -> str:
    return "\n".join(
        [
            f"[asana-work-picker] advisor {config.worker_label} {clock}",
            f"Question: {one_line(question, 180)}",
            f"Gist: {one_line(gist, 180)}",
        ]
    )


def field_gids(config: Config, fields: list[CustomField]) -> dict[str, str]:
    """Map Status, Worker, and Responsible bot names to this project's field gids.

    Reads must use these gids. A task can carry another project's field with the
    same name, and a name-only match would describe the wrong card.
    """
    gids: dict[str, str] = {}
    for name, subtype in (
        (config.fields.status, "enum"),
        (config.fields.worker, "enum"),
    ):
        try:
            gids[name] = require_field(fields, name, subtype).gid
        except WorkPickerError:
            continue
    bot = _optional_field(fields, config.fields.responsible_bot)
    if bot is not None:
        gids[config.fields.responsible_bot] = bot.gid
    return gids


def _optional_field(fields: list[CustomField], name: str) -> CustomField | None:
    """Pick the text Responsible bot field, the same field setup prefers."""
    return _find(fields, name, "text")
