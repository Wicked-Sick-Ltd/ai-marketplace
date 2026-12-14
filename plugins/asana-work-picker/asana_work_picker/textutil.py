"""Small text helpers shared by the selector, advisor, and summary."""

from __future__ import annotations

import re

REPO_RE = re.compile(
    r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?(?=[/?#&\s,)'\"\]>]|$)"
)
PR_OR_BRANCH_RE = re.compile(
    r"https?://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/(?:pull/\d+|tree/[^\s)]+)"
)
ISSUE_RE = re.compile(
    r"https?://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/issues/\d+"
)
SECRET_RE = re.compile(
    r"(?i)(bearer\s+\S+|ghp_\S+|github_pat_\S+|sk-\S+|xox[baprs]-\S+"
    r"|hooks\.slack\.com/\S+|op://\S+|ASANA_ACCESS_TOKEN=\S+)"
)

STUCK_MARKER = "[asana-work-picker] stuck"
RUNNER_PREFIX = "[asana-work-picker]"


def repo_hints(*blobs: str) -> tuple[str, ...]:
    found: list[str] = []
    for blob in blobs:
        for match in REPO_RE.findall(blob or ""):
            name = match[:-4] if match.endswith(".git") else match
            if name not in found:
                found.append(name)
    return tuple(found)


def linked_work(notes: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(PR_OR_BRANCH_RE.findall(notes or "")))


def issue_urls(text: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(ISSUE_RE.findall(text or "")))


def redact(text: str) -> str:
    return SECRET_RE.sub("***", text or "")


def one_line(text: str, limit: int = 180) -> str:
    """Keep the first non-empty line and drop the rest of a multi-line dump."""
    parts = [part.strip() for part in (text or "").splitlines() if part.strip()]
    cleaned = redact(parts[0] if parts else "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1].rstrip() + "…"


def contains_pattern(haystack: str, patterns: tuple[str, ...]) -> str:
    folded = (haystack or "").lower()
    for pattern in patterns:
        if pattern and pattern.lower() in folded:
            return pattern
    return ""
