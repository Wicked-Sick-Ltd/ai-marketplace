"""Land-policy decision. Advisor output is accepted and ignored."""

from __future__ import annotations

from dataclasses import dataclass

from asana_work_picker.textutil import contains_pattern

_MARKERS = ("dnm", "wip", "hold")


@dataclass(frozen=True)
class LandFacts:
    ci_green: bool
    unresolved_threads: int
    draft: bool
    title: str = ""
    labels: tuple[str, ...] = ()
    repo: str = ""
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
    if facts.repo and (
        contains_pattern(facts.repo, facts.deny) or contains_pattern(facts.repo, facts.hold_repos)
    ):
        return "needs-review"
    if facts.blast_radius != "low":
        return "needs-review"
    return "merge"


def _marked(title: str, labels: tuple[str, ...]) -> bool:
    tokens = {part.strip("[](){}:.,").lower() for part in (title or "").split()}
    tokens.update(label.strip().lower() for label in labels)
    return any(marker in tokens for marker in _MARKERS)
