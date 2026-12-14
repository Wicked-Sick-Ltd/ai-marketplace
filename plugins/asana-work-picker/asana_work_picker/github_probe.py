"""Look up existing pull requests and issue state with gh.

The Asana token is removed from the child environment. It is never an argument.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable

from asana_work_picker.asana import scrub_env
from asana_work_picker.textutil import issue_urls

Runner = Callable[[list[str], dict[str, str]], tuple[int, str, str]]


def gh_search_argv(query: str) -> list[str]:
    return ["gh", "search", "prs", "--limit", "5", "--json", "url,state,title", query]


def gh_issue_view_argv(url: str) -> list[str]:
    return ["gh", "issue", "view", url, "--json", "state,url"]


def gh_issue_create_argv(repo: str, title: str, body: str) -> list[str]:
    return ["gh", "issue", "create", "--repo", repo, "--title", title, "--body", body]


class GithubProbe:
    def __init__(self, runner: Runner | None = None, hidden_env: tuple[str, ...] = ()) -> None:
        self._runner = runner or _subprocess_runner
        self._hidden_env = hidden_env
        self.warning = ""

    def search(self, gid: str, title: str, repos: tuple[str, ...] = ()) -> tuple[str, ...]:
        hits: list[str] = []
        code, out, _err = self._run(gh_search_argv(gid))
        if code != 0:
            self.warning = "gh search failed; linked pull requests in the card text are still checked"
        else:
            hits.extend(_urls(out))
        # A title match is ownership evidence only inside a repository the
        # card already names. A global title query is not.
        if title and len(title) >= 12:
            for repo in repos:
                query = f"{title} repo:{repo} in:title"
                code, out, _err = self._run(gh_search_argv(query))
                if code != 0:
                    self.warning = "gh search failed; linked pull requests in the card text are still checked"
                    continue
                hits.extend(_title_urls(out, title, repo))
        return tuple(dict.fromkeys(hits))

    def issue_state(self, url: str) -> str:
        code, out, _err = self._run(gh_issue_view_argv(url))
        if code != 0:
            return "unknown"
        try:
            payload = json.loads(out)
        except json.JSONDecodeError:
            return "unknown"
        state = str(payload.get("state") or "").lower()
        if state in ("open", "closed"):
            return state
        return "unknown"

    def create_issue(self, repo: str, title: str, body: str) -> str:
        code, out, _err = self._run(gh_issue_create_argv(repo, title, body))
        if code != 0 or not out.strip():
            raise RuntimeError("github issue was not created")
        return out.strip().splitlines()[-1].strip()

    def states_for_tasks(self, texts: list[str]) -> dict[str, str]:
        states: dict[str, str] = {}
        for text in texts:
            for url in issue_urls(text):
                if url not in states:
                    states[url] = self.issue_state(url)
        return states

    def _run(self, argv: list[str]) -> tuple[int, str, str]:
        return self._runner(argv, scrub_env(extra=self._hidden_env))


def _subprocess_runner(argv: list[str], env: dict[str, str]) -> tuple[int, str, str]:
    try:
        completed = subprocess.run(
            argv,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return 1, "", ""
    return completed.returncode, completed.stdout, completed.stderr


def _title_urls(raw: str, title: str, repo: str) -> list[str]:
    """Keep hits whose URL is in ``repo`` and whose title contains ``title``."""
    needle = f"/{repo.lower()}/"
    wanted = title.lower()
    urls: list[str] = []
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(payload, list):
        return []
    for item in payload:
        if not isinstance(item, dict) or not item.get("url"):
            continue
        url = str(item["url"])
        item_title = str(item.get("title") or "")
        if needle not in url.lower() or wanted not in item_title.lower():
            continue
        urls.append(url)
    return urls


def _urls(raw: str) -> list[str]:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(payload, list):
        return []
    urls = []
    for item in payload:
        if isinstance(item, dict) and item.get("url"):
            urls.append(str(item["url"]))
    return urls
