"""Run summary written to stdout and, when configured, to one Asana card."""

from __future__ import annotations

from asana_work_picker.textutil import redact


def format_summary(report: dict) -> str:
    """Render a summary from names and reasons. Secret-shaped text is redacted."""
    lines = ["asana-work-picker run summary", f"worker: {redact(str(report.get('worker') or ''))}"]
    projects = report.get("projects") or []
    lines.append("projects: " + (", ".join(str(name) for name in projects) if projects else "none"))
    lines.append("field changes:")
    changes = report.get("field_changes") or []
    if changes:
        for change in changes:
            option = f" option {change.get('option')}" if change.get("option") else ""
            lines.append(
                f"  - {change.get('action')} {change.get('field')}{option} on {change.get('project')}"
            )
    else:
        lines.append("  - none")
    lines.append("picked:")
    for name in report.get("picks") or []:
        lines.append(f"  - {name}")
    if not report.get("picks"):
        lines.append("  - none")
    lines.append("blocked:")
    blocked = report.get("blocked") or []
    if blocked:
        for item in blocked:
            waiting = ", ".join(item.get("waiting_on") or []) or "an unfinished dependency"
            lines.append(f"  - {item.get('name')} waits on: {waiting}")
    else:
        lines.append("  - none")
    lines.append("cycles:")
    cycles = report.get("cycles") or []
    if cycles:
        for cycle in cycles:
            lines.append("  - " + " -> ".join(str(part) for part in cycle))
    else:
        lines.append("  - none")
    lines.append("advisor:")
    advice = report.get("advisor") or []
    if advice:
        for item in advice:
            lines.append(
                f"  - {redact(str(item.get('question') or ''))} | {redact(str(item.get('gist') or item.get('status') or ''))}"
            )
    else:
        lines.append("  - none")
    lines.append("escalations:")
    for item in report.get("escalations") or []:
        lines.append(
            f"  - {item.get('name')}: {redact(str(item.get('reason') or ''))} ({redact(str(item.get('links') or ''))})"
        )
    if not report.get("escalations"):
        lines.append("  - none")
    lines.append("outcomes:")
    for item in report.get("outcomes") or []:
        pr = f" {redact(str(item.get('pr') or ''))}" if item.get("pr") else ""
        lines.append(f"  - {item.get('name')}: {item.get('result')}{pr}")
    if not report.get("outcomes"):
        lines.append("  - none")
    return redact("\n".join(lines))
