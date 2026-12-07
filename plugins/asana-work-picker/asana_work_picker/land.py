"""Land-policy decision. Advisor output is accepted and ignored."""

from __future__ import annotations

import re
from dataclasses import dataclass

from asana_work_picker.textutil import contains_pattern

# Whole words, so "WIP:fix" and "[DNM]Fix" count. "swipe" and "placeholder" do not.
_MARKER_RE = re.compile(r"\b(?:dnm|wip|hold)\b", re.IGNORECASE)


@dataclass(frozen=True)
class LandFacts:
    ci_green: bool
    unresolved_threads: int
    draft: bool
    title: str = ""
    labels: tuple[str, ...] = ()
    repo: str = ""
    allow: tuple[str, ...] = ()
    deny: tuple[str, ...] = ()
    hold_repos: tuple[str, ...] = ()
    blast_radius: str = "high"


def land_decision(policy: str, facts: LandFacts, advice: str = "") -> str:
    """Return ``merge`` or ``needs-review``. ``advice`` never changes the result."""
    del advice
    if policy != "merge":
        return "needs-review"
    if not facts.ci_green or facts.unresolved_threads != 0 or facts.draft:
        return "needs-review"
    if _marked(facts.title, facts.labels):
        return "needs-review"
    if not _repo_may_merge(facts):
        return "needs-review"
    if facts.blast_radius != "low":
        return "needs-review"
    return "merge"


def _repo_may_merge(facts: LandFacts) -> bool:
    """A merge needs a named repo when allow, deny, or hold patterns exist."""
    needs_name = bool(facts.allow or facts.deny or facts.hold_repos)
    if not facts.repo:
        return not needs_name
    if contains_pattern(facts.repo, facts.deny) or contains_pattern(facts.repo, facts.hold_repos):
        return False
    if facts.allow and facts.repo.lower() not in {item.lower() for item in facts.allow}:
        return False
    return True


def _marked(title: str, labels: tuple[str, ...]) -> bool:
    blob = "\n".join((title or "", *labels))
    return _MARKER_RE.search(blob) is not None
