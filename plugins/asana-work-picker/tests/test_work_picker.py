"""Mocked tests for selection, fields, advisor, escalation, and the client."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from asana_work_picker.actions import claim_values, unclaim_values  # noqa: E402
from asana_work_picker.advisor import (  # noqa: E402
    AdvisorResult,
    ambiguity_question,
    consult,
    decide_action,
    gist_from,
    score_assessment,
)
from asana_work_picker.asana import AsanaClient, scrub_env  # noqa: E402
from asana_work_picker.config import load_config  # noqa: E402
from asana_work_picker.errors import WorkPickerError  # noqa: E402
from asana_work_picker.escalate import escalate, resolve_slack, reuse_or_create  # noqa: E402
from asana_work_picker.fields import ensure_project_fields  # noqa: E402
from asana_work_picker.github_probe import GithubProbe, gh_search_argv  # noqa: E402
from asana_work_picker.land import LandFacts, land_decision  # noqa: E402
from asana_work_picker.model import CustomField, Dep, EnumOption, Project, Story, Task  # noqa: E402
from asana_work_picker.select import final_claim_block, find_cycles, plan_cards  # noqa: E402
from asana_work_picker.textutil import STUCK_MARKER  # noqa: E402
from asana_work_picker.summary import format_summary  # noqa: E402

EXAMPLE = ROOT / "work-picker.config.example.yaml"


def _config(text: str | None = None):
    if text is None:
        return load_config(EXAMPLE)
    handle = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8")
    handle.write(text)
    handle.close()
    try:
        return load_config(Path(handle.name))
    finally:
        os.unlink(handle.name)


def _task(gid, name, **kwargs):
    return Task(gid=gid, name=name, **kwargs)


def _plan(roots, config=None, **kwargs):
    config = config or _config("workspace: Demo\n")
    defaults = dict(
        me_gid="me",
        hits={},
        issue_states={},
        edges={},
        names={},
        completed={},
        completed_extra=set(),
        in_flight=0,
    )
    defaults.update(kwargs)
    return plan_cards(roots, config, **defaults)


class DiscoverTests(unittest.TestCase):
    def test_explicit_gid_is_unioned_with_the_name_pattern(self):
        from asana_work_picker.board import discover_projects

        class Client:
            def list_projects(self, workspace_gid):
                return [Project("p1", "code: api"), Project("p2", "notes")]

            def get_project(self, gid):
                return Project(gid, "special")

        config = _config("workspace: Demo\nproject_gids:\n  - listed-extra\n")
        found = discover_projects(Client(), config, "ws")
        self.assertEqual([project.name for project in found], ["code: api", "special"])

    def test_subtask_listed_before_its_parent_is_not_picked_twice(self):
        from asana_work_picker.board import load_board, select_board
        from asana_work_picker.model import Section

        class Client:
            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_custom_fields(self, workspace_gid):
                return []

            def list_project_fields(self, project_gid):
                return []

            def list_sections(self, project_gid):
                return [Section("s", "Ready")]

            def list_section_task_gids(self, section_gid):
                return [("child", False), ("parent", False)]

            def get_task(self, gid):
                return {
                    "gid": gid,
                    "name": "Child" if gid == "child" else "Parent",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def list_subtasks(self, gid):
                if gid == "parent":
                    return [("child", False)]
                return []

        config = _config("workspace: Demo\n")
        board = load_board(Client(), config, dry_run=True)
        selection = select_board(board, config, me_gid="me", hits={}, issue_states={})
        self.assertEqual([task.name for task in selection.picks], ["Child"])
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Parent"], "parent_has_incomplete_subtasks")

    def test_board_subtask_inherits_an_absent_parents_restrictions(self):
        from asana_work_picker.board import load_board, select_board
        from asana_work_picker.model import Section

        class Client:
            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_custom_fields(self, workspace_gid):
                return []

            def list_project_fields(self, project_gid):
                return []

            def list_sections(self, project_gid):
                return [Section("s", "Ready")]

            def list_section_task_gids(self, section_gid):
                return [("child", False)]

            def get_task(self, gid):
                if gid == "child":
                    return {
                        "gid": "child",
                        "name": "Fix the parser",
                        "notes": "",
                        "completed": False,
                        "parent": {"gid": "parent"},
                        "custom_fields": [],
                        "memberships": [
                            {
                                "project": {"gid": "p", "name": "code: api"},
                                "section": {"name": "Ready"},
                            }
                        ],
                    }
                return {
                    "gid": "parent",
                    "name": "Finance migration",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "other", "name": "notes"},
                            "section": {"name": "Backlog"},
                        }
                    ],
                }

            def list_dependencies(self, gid):
                if gid == "parent":
                    return [Dep("x", "Outside", completed=False)]
                return []

            def list_stories(self, gid):
                return []

            def list_subtasks(self, gid):
                return []

        config = _config("workspace: Demo\nsections:\n  - Ready\n")
        board = load_board(Client(), config, dry_run=True)
        child = next(task for task in iter_from(board.roots) if task.gid == "child")
        self.assertEqual(child.project_name, "code: api")
        self.assertEqual(child.section_name, "Ready")
        selection = select_board(
            board,
            config,
            me_gid="me",
            hits={},
            issue_states={},
        )
        self.assertEqual(selection.picks, [])
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Fix the parser"], "hold")

        class BlockingParent(Client):
            def get_task(self, gid):
                row = super().get_task(gid)
                if gid == "parent":
                    row = dict(row)
                    row["name"] = "Parser"
                return row

        blocked_board = load_board(BlockingParent(), config, dry_run=True)
        blocked = select_board(
            blocked_board,
            config,
            me_gid="me",
            hits={},
            issue_states={},
        )
        self.assertEqual(blocked.picks, [])
        waiting = {task.name: names for task, names in blocked.blocked}
        self.assertEqual(waiting["Fix the parser"], ("Outside",))

    def test_sibling_dependencies_are_not_external_prerequisites(self):
        from asana_work_picker.board import load_board, select_board
        from asana_work_picker.model import Section

        class Client:
            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_custom_fields(self, workspace_gid):
                return []

            def list_project_fields(self, project_gid):
                return []

            def list_sections(self, project_gid):
                return [Section("s", "Ready")]

            def list_section_task_gids(self, section_gid):
                return [("a", False), ("b", False)]

            def get_task(self, gid):
                if gid in ("a", "b"):
                    return {
                        "gid": gid,
                        "name": "Alpha" if gid == "a" else "Beta",
                        "notes": "",
                        "completed": False,
                        "parent": {"gid": "parent"},
                        "custom_fields": [],
                        "memberships": [
                            {
                                "project": {"gid": "p", "name": "code: api"},
                                "section": {"name": "Ready"},
                            }
                        ],
                    }
                return {
                    "gid": "parent",
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [],
                }

            def list_dependencies(self, gid):
                if gid == "parent":
                    return [
                        Dep("a", "Alpha", completed=False),
                        Dep("b", "Beta", completed=False),
                    ]
                return []

            def list_stories(self, gid):
                return []

            def list_subtasks(self, gid):
                if gid == "parent":
                    return [("a", False), ("b", False)]
                return []

        config = _config("workspace: Demo\n")
        board = load_board(Client(), config, dry_run=True)
        selection = select_board(board, config, me_gid="me", hits={}, issue_states={})
        self.assertEqual(selection.cycles, [])
        self.assertEqual([task.name for task in selection.picks], ["Alpha", "Beta"])

    def test_child_keeps_its_own_matched_section(self):
        from asana_work_picker.board import load_board, select_board
        from asana_work_picker.model import Section

        class Client:
            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_custom_fields(self, workspace_gid):
                return []

            def list_project_fields(self, project_gid):
                return []

            def list_sections(self, project_gid):
                return [Section("ready", "Ready"), Section("backlog", "Backlog")]

            def list_section_task_gids(self, section_gid):
                if section_gid == "ready":
                    return [("parent", False)]
                return []

            def get_task(self, gid):
                if gid == "parent":
                    return {
                        "gid": "parent",
                        "name": "Parent",
                        "notes": "",
                        "completed": False,
                        "custom_fields": [],
                        "memberships": [
                            {
                                "project": {"gid": "p", "name": "code: api"},
                                "section": {"name": "Ready"},
                            }
                        ],
                    }
                return {
                    "gid": "child",
                    "name": "Child",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Backlog"},
                        }
                    ],
                }

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def list_subtasks(self, gid):
                if gid == "parent":
                    return [("child", False)]
                return []

        config = _config("workspace: Demo\nsections:\n  - Ready\n")
        board = load_board(Client(), config, dry_run=True)
        child = next(task for task in iter_from(board.roots) if task.gid == "child")
        self.assertEqual(child.section_name, "Backlog")
        selection = select_board(board, config, me_gid="me", hits={}, issue_states={})
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Child"], "section")
        self.assertEqual(selection.picks, [])

    def test_unrelated_child_membership_keeps_the_parent_section(self):
        from asana_work_picker.board import load_board, select_board
        from asana_work_picker.model import Section

        class Client:
            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_custom_fields(self, workspace_gid):
                return []

            def list_project_fields(self, project_gid):
                return []

            def list_sections(self, project_gid):
                return [Section("ready", "Ready")]

            def list_section_task_gids(self, section_gid):
                return [("parent", False)]

            def get_task(self, gid):
                if gid == "parent":
                    return {
                        "gid": "parent",
                        "name": "Parent",
                        "notes": "",
                        "completed": False,
                        "custom_fields": [],
                        "memberships": [
                            {
                                "project": {"gid": "p", "name": "code: api"},
                                "section": {"name": "Ready"},
                            }
                        ],
                    }
                return {
                    "gid": "child",
                    "name": "Child",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "notes", "name": "notes"},
                            "section": {"name": "Inbox"},
                        }
                    ],
                }

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def list_subtasks(self, gid):
                if gid == "parent":
                    return [("child", False)]
                return []

        config = _config("workspace: Demo\nsections:\n  - Ready\n")
        board = load_board(Client(), config, dry_run=True)
        child = next(task for task in iter_from(board.roots) if task.gid == "child")
        self.assertEqual(child.project_name, "code: api")
        self.assertEqual(child.section_name, "Ready")
        selection = select_board(board, config, me_gid="me", hits={}, issue_states={})
        self.assertEqual([task.name for task in selection.picks], ["Child"])

    def test_ancestor_worker_comes_from_the_matched_board(self):
        from asana_work_picker.board import load_board, select_board
        from asana_work_picker.model import Section

        class Client:
            calls = 0

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_custom_fields(self, workspace_gid):
                return []

            def list_project_fields(self, project_gid):
                if project_gid == "p":
                    return [CustomField("wk", "Worker", "enum", (EnumOption("o", "someone"),))]
                return []

            def list_sections(self, project_gid):
                return [Section("s", "Ready")]

            def list_section_task_gids(self, section_gid):
                return [("child", False), ("child2", False)]

            def get_task(self, gid):
                if gid in ("child", "child2"):
                    return {
                        "gid": gid,
                        "name": "Parser" if gid == "child" else "Parser two",
                        "notes": "",
                        "completed": False,
                        "parent": {"gid": "parent"},
                        "custom_fields": [],
                        "memberships": [
                            {
                                "project": {"gid": "p", "name": "code: api"},
                                "section": {"name": "Ready"},
                            }
                        ],
                    }
                return {
                    "gid": "parent",
                    "name": "Parser parent",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [
                        {
                            "gid": "wk",
                            "name": "Worker",
                            "resource_subtype": "enum",
                            "enum_value": {"gid": "o", "name": "someone"},
                        }
                    ],
                    "memberships": [
                        {"project": {"gid": "other", "name": "notes"}, "section": {"name": "Inbox"}},
                        {"project": {"gid": "p", "name": "code: api"}, "section": {"name": "Ready"}},
                    ],
                }

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def list_subtasks(self, gid):
                if gid == "parent":
                    Client.calls += 1
                    return [("a", False), ("b", False)]
                return []

        config = _config("workspace: Demo\n")
        Client.calls = 0
        board = load_board(Client(), config, dry_run=True)
        selection = select_board(board, config, me_gid="me", hits={}, issue_states={})
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Parser"], "parent_claimed_worker")
        self.assertEqual(reasons["Parser two"], "parent_claimed_worker")
        self.assertEqual(selection.picks, [])
        self.assertEqual(Client.calls, 1)


def iter_from(tasks):
    for task in tasks:
        yield task
        yield from iter_from(task.children)


class ConfigTests(unittest.TestCase):
    def test_example_loads_defaults(self):
        config = _config()
        self.assertEqual(config.workspace, "Example workspace")
        self.assertEqual(config.project_name_pattern, "^code: ")
        self.assertEqual(config.max_prs_in_flight, 3)
        self.assertEqual(config.land_policy, "needs-review")
        self.assertTrue(config.ensure_fields)
        self.assertIn("finance", config.hold_title)
        self.assertIn("prod db", config.hold_tags)
        self.assertIn("prod db", config.hold_repos)
        self.assertEqual(config.advisor.timeout_seconds, 60)
        self.assertFalse(config.advisor.enabled)
        self.assertEqual(config.coordination.slack_webhook_env, "SLACK_WEBHOOK_URL")
        self.assertEqual(config.fields.status_options.ordered()[0], "to-do")

    def test_example_has_no_secrets_or_gids(self):
        text = EXAMPLE.read_text(encoding="utf-8")
        self.assertNotIn("http", text)
        self.assertNotIn("@", text)
        self.assertIsNone(__import__("re").search(r"\d{6,}", text))

    def test_empty_slack_env_stays_empty(self):
        config = _config('workspace: Demo\ncoordination:\n  slack_webhook_env: ""\n')
        self.assertEqual(config.coordination.slack_webhook_env, "")

    def test_minimal_config_keeps_holds(self):
        config = _config("workspace: Demo\n")
        self.assertIn("billing", config.hold_repos)
        self.assertIn("prod db", config.hold_tags)
        self.assertTrue(config.ensure_fields)

    def test_example_prod_db_tag_is_a_hold(self):
        config = _config()
        selection = _plan([_task("t", "Migrate rows", tags=("prod db",))], config=config)
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Migrate rows"], "hold")
        self.assertEqual(selection.picks, [])

    def test_explicit_holds_replace_defaults(self):
        config = _config(
            "workspace: Demo\n"
            "holds:\n"
            "  title:\n"
            "    - finance\n"
            "  tags:\n"
            "    - finance\n"
        )
        self.assertEqual(config.hold_title, ("finance",))
        self.assertEqual(config.hold_tags, ("finance",))
        self.assertEqual(config.hold_repos, ())
        self.assertTrue(config.holds_explicit)
        selection = _plan([_task("t", "Migrate rows", tags=("prod db",))], config=config)
        self.assertEqual([task.name for task in selection.picks], ["Migrate rows"])

    def test_rejects_secret_shaped_values(self):
        for value in (
            "https://hooks.slack.com/services/T/B/X",
            "op://vault/item/field",
            "person@example.com",
            "ghp_abcdefghijklmnopqrstuvwxyz",
        ):
            with self.assertRaises(WorkPickerError):
                _config(f"workspace: Demo\nsummary_task: '{value}'\n")

    def test_advisor_requires_names_when_enabled(self):
        with self.assertRaises(WorkPickerError):
            _config("workspace: Demo\nadvisor:\n  enabled: true\n")


class SelectTests(unittest.TestCase):
    def test_board_order_and_cap(self):
        roots = [
            _task("a", "First", sequence=1),
            _task("b", "Second", sequence=2),
            _task("c", "Third", sequence=3),
        ]
        selection = _plan(roots, in_flight=0)
        self.assertEqual([task.name for task in selection.picks], ["First", "Second", "Third"])
        capped = _plan(roots, in_flight=2)
        self.assertEqual([task.name for task in capped.picks], ["First"])
        self.assertEqual([task.name for task in capped.deferred_ready], ["Second", "Third"])

    def test_skips_claimed_assigned_and_existing_work(self):
        roots = [
            _task("w", "Worker set", worker_name="other"),
            _task("s", "In progress", status_name="in progress"),
            _task("a", "Assigned", assignee_gid="someone"),
            _task("p", "Has PR", notes="https://github.com/acme/api/pull/4"),
            _task("t", "To do", status_name="to-do"),
            _task("e", "Empty status"),
        ]
        selection = _plan(roots, hits={"p": ("https://github.com/acme/api/pull/9",)})
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Worker set"], "claimed_worker")
        self.assertEqual(reasons["In progress"], "claimed_status")
        self.assertEqual(reasons["Assigned"], "assigned")
        self.assertEqual(reasons["Has PR"], "existing_work")
        self.assertEqual([task.name for task in selection.picks], ["To do", "Empty status"])

    def test_final_claim_keeps_an_answered_stuck_card(self):
        config = _config("workspace: Demo\nsections:\n  - Ready\n")
        answered = _task(
            "t",
            "Parser",
            status_name="stuck",
            section_name="Ready",
            stories=(
                Story("s1", "2026-01-01T00:00:00Z", f"{STUCK_MARKER} question"),
                Story("s2", "2026-01-02T00:00:00Z", "Yes, do that.", created_by_gid="owner"),
            ),
        )
        self.assertEqual(final_claim_block(answered, config, "me", {}, {}), "")
        unanswered = _task(
            "u",
            "Parser",
            status_name="stuck",
            section_name="Ready",
            stories=(Story("s1", "2026-01-01T00:00:00Z", f"{STUCK_MARKER} question"),),
        )
        self.assertEqual(final_claim_block(unanswered, config, "me", {}, {}), "stuck")
        review = _task("r", "Parser", status_name="needs review", section_name="Ready")
        self.assertEqual(final_claim_block(review, config, "me", {}, {}), "claimed_status")
        moved = _task("m", "Parser", status_name="to-do", section_name="Backlog")
        self.assertEqual(final_claim_block(moved, config, "me", {}, {}), "section")
        blocked = _task(
            "b",
            "Parser",
            status_name="to-do",
            section_name="Ready",
            dependencies=(Dep("dep", "Other", False),),
        )
        self.assertEqual(final_claim_block(blocked, config, "me", {}, {}), "dependency")
        finished = _task(
            "f",
            "Parser",
            status_name="to-do",
            section_name="Ready",
            dependencies=(Dep("dep", "Other", True),),
        )
        self.assertEqual(final_claim_block(finished, config, "me", {}, {}), "")

    def test_hold_and_repo_policy(self):
        config = _config(
            "workspace: Demo\n"
            "repos:\n"
            "  allow:\n"
            "    - acme/api\n"
            "  deny:\n"
            "    - acme/payroll\n"
        )
        roots = [
            _task("h", "Fix finance export"),
            _task("t", "Tagged", tags=("infra",)),
            _task("d", "Denied", notes="https://github.com/acme/payroll"),
            _task("n", "Not allowed", notes="https://github.com/acme/other"),
            _task("ok", "Allowed", notes="https://github.com/acme/api"),
        ]
        selection = _plan(roots, config=config)
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Fix finance export"], "hold")
        self.assertEqual(reasons["Tagged"], "hold")
        self.assertEqual(reasons["Denied"], "repo_denied")
        self.assertEqual(reasons["Not allowed"], "repo_not_allowed")
        self.assertEqual([task.name for task in selection.picks], ["Allowed"])

    def test_grandchild_is_the_unit_of_work(self):
        grand = _task("g", "Grand", sequence=1)
        mid = _task("m", "Mid", sequence=2, children=(grand,))
        parent = _task("p", "Parent", sequence=3, children=(mid,))
        selection = _plan([parent])
        self.assertEqual([task.name for task in selection.picks], ["Grand"])
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Parent"], "parent_has_incomplete_subtasks")
        self.assertEqual(reasons["Mid"], "parent_has_incomplete_subtasks")

    def test_subtasks_replace_parent(self):
        child_a = _task("a", "Child A", sequence=1)
        child_b = _task("b", "Child B", sequence=2)
        parent = _task("p", "Parent", sequence=3, children=(child_a, child_b))
        done_child = _task("d", "Done child", completed=True)
        open_parent = _task("o", "Open parent", sequence=4, children=(done_child,))
        selection = _plan([parent, open_parent])
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Parent"], "parent_has_incomplete_subtasks")
        self.assertEqual([task.name for task in selection.picks], ["Child A", "Child B", "Open parent"])

    def test_claimed_parent_blocks_subtasks(self):
        child = _task("c", "Child", sequence=1)
        parent = _task("p", "Parent", sequence=2, worker_name="someone", children=(child,))
        selection = _plan([parent])
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Child"], "parent_claimed_worker")
        self.assertEqual(selection.picks, [])

    def test_hold_on_parent_covers_subtasks(self):
        child = _task("a", "Typo", sequence=1)
        parent = _task("p", "Billing migration", sequence=2, children=(child,))
        selection = _plan([parent])
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Typo"], "hold")
        self.assertEqual(selection.picks, [])

    def test_dependency_waves_and_external_block(self):
        first = _task("b", "Tokenizer", sequence=1, dependencies=(Dep("a", "Parser", completed=False),))
        second = _task("a", "Parser", sequence=2)
        external = _task(
            "c",
            "Cross project",
            sequence=3,
            dependencies=(Dep("x", "Outside", completed=False),),
        )
        selection = _plan(
            [external, first, second],
            edges={"b": ("a",), "c": ("x",), "a": ()},
            names={"x": "Outside", "a": "Parser"},
            completed={"x": False, "a": False},
        )
        self.assertEqual([task.name for task in selection.picks], ["Parser"])
        self.assertEqual([task.name for wave in selection.later_waves for task in wave], ["Tokenizer"])
        waiting = {task.name: waiting for task, waiting in selection.blocked}
        self.assertEqual(waiting["Tokenizer"], ("Parser",))
        self.assertEqual(waiting["Cross project"], ("Outside",))

    def test_completed_dependency_unblocks(self):
        blocked = _task("a", "After", sequence=1, dependencies=(Dep("b", "Before", completed=False),))
        selection = _plan(
            [blocked],
            edges={"a": ("b",)},
            names={"b": "Before"},
            completed={"b": False},
            completed_extra={"b"},
        )
        self.assertEqual([task.name for task in selection.picks], ["After"])
        self.assertEqual(selection.blocked, [])

    def test_section_filter_covers_a_moved_card_and_its_subtask(self):
        config = _config("workspace: Demo\nsections:\n  - Ready\n")
        ready = _task("a", "Ready card", sequence=1, section_name="Ready")
        moved = _task("b", "Moved", sequence=2, section_name="Backlog")
        child = _task("c", "Child", sequence=1, section_name="Ready")
        parent = _task(
            "p",
            "Parent",
            sequence=3,
            section_name="Backlog",
            children=(child,),
        )
        inherited = _task("i", "Inherited", sequence=4, section_name="Backlog")
        owned_child = _task("oc", "Owned child", sequence=1, section_name="Ready")
        owned_parent = _task(
            "op",
            "Owned parent",
            sequence=5,
            section_name="Backlog",
            worker_name="someone",
            children=(owned_child,),
        )
        selection = _plan([ready, moved, parent, inherited, owned_parent], config=config)
        self.assertEqual([task.name for task in selection.picks], ["Ready card", "Child"])
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Moved"], "section")
        self.assertEqual(reasons["Inherited"], "section")
        self.assertEqual(reasons["Owned child"], "parent_claimed_worker")

    def test_cycle_is_reported_once(self):
        left = _task("a", "Left", sequence=1, dependencies=(Dep("b", "Right", completed=False),))
        right = _task("b", "Right", sequence=2, dependencies=(Dep("a", "Left", completed=False),))
        selection = _plan(
            [left, right],
            edges={"a": ("b",), "b": ("a",)},
            names={"a": "Left", "b": "Right"},
            completed={"a": False, "b": False},
        )
        self.assertEqual(selection.picks, [])
        self.assertEqual(selection.later_waves, [])
        nodes = {name for cycle in selection.cycles for name in cycle}
        self.assertEqual(nodes, {"Left", "Right"})
        self.assertEqual(find_cycles({"a": ("a",)}), [("a", "a")])

    def test_parent_dependency_on_a_descendant_is_not_a_self_cycle(self):
        child = _task("c", "Child", sequence=1)
        parent = _task(
            "p",
            "Parent",
            sequence=2,
            children=(child,),
            dependencies=(Dep("c", "Child", completed=False),),
        )
        selection = _plan(
            [parent],
            edges={"p": ("c",), "c": ()},
            names={"p": "Parent", "c": "Child"},
            completed={"p": False, "c": False},
        )
        self.assertEqual([task.name for task in selection.picks], ["Child"])
        self.assertEqual(selection.cycles, [])

        grand = _task("g", "Grand", sequence=1)
        mid = _task("m", "Mid", sequence=2, children=(grand,))
        root = _task(
            "r",
            "Root",
            sequence=3,
            children=(mid,),
            dependencies=(Dep("g", "Grand", completed=False),),
        )
        nested = _plan(
            [root],
            edges={"r": ("g",), "m": (), "g": ()},
            names={"r": "Root", "g": "Grand"},
            completed={"r": False, "m": False, "g": False},
        )
        self.assertEqual([task.name for task in nested.picks], ["Grand"])
        self.assertEqual(nested.cycles, [])

        waiting_child = _task("c", "Child", sequence=1)
        waiting_parent = _task(
            "p",
            "Parent",
            sequence=2,
            children=(waiting_child,),
            dependencies=(
                Dep("c", "Child", completed=False),
                Dep("x", "Outside", completed=False),
            ),
        )
        waiting = _plan(
            [waiting_parent],
            edges={"p": ("c", "x"), "c": ()},
            names={"x": "Outside"},
            completed={"p": False, "c": False, "x": False},
        )
        self.assertEqual(waiting.picks, [])
        self.assertEqual(waiting.cycles, [])
        blocked = {task.name: names for task, names in waiting.blocked}
        self.assertEqual(blocked["Child"], ("Outside",))

        looping_child = _task(
            "c",
            "Child",
            sequence=1,
            dependencies=(Dep("p", "Parent", completed=False),),
        )
        looping_parent = _task(
            "p",
            "Parent",
            sequence=2,
            children=(looping_child,),
            dependencies=(Dep("c", "Child", completed=False),),
        )
        cycle = _plan(
            [looping_parent],
            edges={"p": ("c",), "c": ("p",)},
            names={"p": "Parent", "c": "Child"},
            completed={"p": False, "c": False},
        )
        self.assertEqual(cycle.picks, [])
        nodes = {name for item in cycle.cycles for name in item}
        self.assertEqual(nodes, {"Parent", "Child"})

    def test_stuck_resume_and_parent_stuck(self):
        answered = _task(
            "s",
            "Answered",
            sequence=1,
            status_name="stuck",
            worker_name="asana-work-picker",
            stories=(
                Story("1", "2026-01-01T00:00:00.000Z", "[asana-work-picker] stuck label"),
                Story("2", "2026-01-02T00:00:00.000Z", "Yes, proceed with the small fix."),
            ),
        )
        waiting = _task(
            "w",
            "Waiting",
            sequence=2,
            status_name="stuck",
            stories=(Story("1", "2026-01-01T00:00:00.000Z", "[asana-work-picker] stuck label"),),
        )
        child = _task("c", "Child of stuck", sequence=3)
        parent = _task("p", "Stuck parent", sequence=4, status_name="stuck", children=(child,), stories=waiting.stories)
        closed = _task(
            "i",
            "Issue closed",
            sequence=5,
            status_name="stuck",
            worker_name="asana-work-picker",
            stories=(
                Story(
                    "9",
                    "2026-01-01T00:00:00.000Z",
                    "[asana-work-picker] stuck label\nLinks: https://github.com/acme/api/issues/12",
                ),
            ),
        )
        selection = _plan(
            [answered, waiting, parent, closed],
            issue_states={"https://github.com/acme/api/issues/12": "closed"},
        )
        self.assertIn("Answered", [task.name for task in selection.resumes])
        self.assertIn("Issue closed", [task.name for task in selection.picks])
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Waiting"], "stuck")
        self.assertEqual(reasons["Child of stuck"], "parent_stuck")

    def test_other_runners_stuck_card_is_not_resumed(self):
        answered = _task(
            "s",
            "Theirs",
            sequence=1,
            status_name="stuck",
            worker_name="someone-else",
            stories=(
                Story("1", "2026-01-01T00:00:00.000Z", "[asana-work-picker] stuck label"),
                Story("2", "2026-01-02T00:00:00.000Z", "Go ahead."),
            ),
        )
        selection = _plan([answered])
        self.assertEqual(selection.resumes, [])
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Theirs"], "claimed_worker")

    def test_denied_parent_blocks_subtasks(self):
        config = _config("workspace: Demo\nrepos:\n  deny:\n    - acme/payroll\n")
        child = _task("c", "Child", sequence=1)
        parent = _task(
            "p",
            "Parent",
            sequence=2,
            notes="https://github.com/acme/payroll",
            children=(child,),
        )
        selection = _plan([parent], config=config)
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Child"], "repo_denied")
        self.assertEqual(selection.picks, [])

    def test_runner_comments_do_not_resume_a_stuck_card(self):
        stuck = (
            Story("1", "2026-01-01T00:00:00.000Z", "[asana-work-picker] stuck label", created_by_gid="me"),
            Story("2", "2026-01-02T00:00:00.000Z", "asana-work-picker run summary", created_by_gid="me"),
            Story("3", "2026-01-03T00:00:00.000Z", "Noted.", created_by_gid="me"),
        )
        card = _task(
            "s",
            "Waiting",
            sequence=1,
            status_name="stuck",
            worker_name="asana-work-picker",
            stories=stuck,
        )
        selection = _plan([card])
        self.assertEqual(selection.resumes, [])
        owner = _task(
            "o",
            "Answered by owner",
            sequence=2,
            status_name="stuck",
            worker_name="asana-work-picker",
            stories=stuck[:1] + (Story("4", "2026-01-04T00:00:00.000Z", "Yes, do it.", created_by_gid="owner"),),
        )
        resumed = _plan([owner])
        self.assertEqual([task.name for task in resumed.resumes], ["Answered by owner"])

    def test_resume_waits_on_an_open_dependency(self):
        answered = _task(
            "s",
            "Answered",
            sequence=1,
            status_name="stuck",
            worker_name="asana-work-picker",
            dependencies=(Dep("b", "Before", completed=False),),
            stories=(
                Story("1", "2026-01-01T00:00:00.000Z", "[asana-work-picker] stuck label"),
                Story("2", "2026-01-02T00:00:00.000Z", "Yes, do it.", created_by_gid="owner"),
            ),
        )
        selection = _plan(
            [answered],
            edges={"s": ("b",)},
            names={"b": "Before"},
            completed={"b": False},
        )
        self.assertEqual(selection.picks, [])
        self.assertEqual(selection.resumes, [])
        self.assertEqual(selection.blocked[0][0].name, "Answered")

    def test_query_string_does_not_hide_a_denied_repo(self):
        config = _config("workspace: Demo\nrepos:\n  deny:\n    - acme/payroll\n")
        card = _task("d", "Payroll link", notes="https://github.com/acme/payroll?tab=readme")
        selection = _plan([card], config=config)
        reasons = {task.name: reason for task, reason in selection.skipped}
        self.assertEqual(reasons["Payroll link"], "repo_denied")


class FieldTests(unittest.TestCase):
    def test_creates_missing_fields_and_options(self):
        store = _FieldStore()
        project = Project("p1", "code: api")
        changes = ensure_project_fields(store, "ws", project, _config(), dry_run=False)
        actions = [change.action for change in changes]
        self.assertEqual(actions.count("create_field"), 3)
        self.assertIn("to-do", [change.option for change in changes])
        self.assertIn("asana-work-picker", [change.option for change in changes])
        self.assertIn(("create_text", "Responsible bot"), store.writes)
        self.assertTrue(any(item[0] == "attach" for item in store.writes))
        self.assertFalse(any(item[0] in ("delete", "rename", "reorder", "put_task") for item in store.writes))

    def test_reuses_workspace_field_and_appends_missing_option(self):
        status = CustomField(
            "f-status",
            "Status",
            "enum",
            (EnumOption("o-done", "done"), EnumOption("o-todo", "to-do")),
        )
        store = _FieldStore(workspace=[status])
        changes = ensure_project_fields(
            store, "ws", Project("p1", "code: api"), _config(), dry_run=False
        )
        option_writes = [item for item in store.writes if item[0] == "add_option"]
        self.assertEqual(
            [item[2] for item in option_writes if item[1] == "f-status"],
            ["in progress", "needs review", "stuck"],
        )
        self.assertTrue(any(change.action == "add_existing_field" and change.field == "Status" for change in changes))
        self.assertFalse(any(item[0] == "create_enum" and item[1] == "Status" for item in store.writes))

    def test_dry_run_reports_without_writes(self):
        store = _FieldStore()
        changes = ensure_project_fields(
            store, "ws", Project("p1", "code: api"), _config(), dry_run=True
        )
        self.assertTrue(changes)
        self.assertEqual(store.writes, [])

    def test_disabled_ensure_does_not_read(self):
        config = _config("workspace: Demo\nensure_fields: false\n")

        class Boom:
            def list_custom_fields(self, workspace_gid):
                raise AssertionError("read")

        self.assertEqual(
            ensure_project_fields(Boom(), "ws", Project("p", "code: api"), config, dry_run=False),
            [],
        )

    def test_second_pass_is_empty(self):
        store = _FieldStore()
        project = Project("p1", "code: api")
        config = _config()
        ensure_project_fields(store, "ws", project, config, dry_run=False)
        store.project = list(store.workspace)
        store.writes.clear()
        again = ensure_project_fields(store, "ws", project, config, dry_run=False)
        self.assertEqual(again, [])
        self.assertEqual(store.writes, [])


class AdvisorLandTests(unittest.TestCase):
    def test_gist_is_one_line_and_redacted(self):
        gist = gist_from("Use the parser ghp_abcdefghijklmnopqrstuvwxyz now.\nmore detail")
        self.assertNotIn("\n", gist)
        self.assertNotIn("ghp_", gist)
        self.assertNotIn("more detail", gist)
        self.assertIn("***", gist)
        blocks = gist_from(
            {
                "content": [
                    {
                        "type": "text",
                        "text": "Ship the parser.\nsecond line ghp_abcdefghijklmnopqrstuvwxyz",
                    },
                    {"type": "text", "text": "ignored"},
                ]
            }
        )
        self.assertIn("Ship the parser", blocks)
        self.assertNotIn("\n", blocks)
        self.assertNotIn("second line", blocks)
        self.assertNotIn("ghp_", blocks)
        self.assertNotIn("content", blocks)
        self.assertEqual(gist_from({"tool_calls": [{"id": "call-1"}]}), "")

    def test_timeout_and_missing_advisor_escalate(self):
        config = _config(
            "workspace: Demo\n"
            "advisor:\n"
            "  enabled: true\n"
            "  server: cognitive-proxy\n"
            "  tool: query_twin\n"
            "  timeout_seconds: 1\n"
            "  arguments:\n"
            "    query: '{question}'\n"
        )
        task = _task("t", "Ambiguous card")

        class Slow:
            def call_tool(self, server, tool, arguments):
                import time

                time.sleep(2)
                return "too late"

        timed = consult(config, "Is this clear?", task, Slow())
        self.assertEqual(timed.status, "timeout")
        self.assertEqual(decide_action("unclear", timed), "escalate")
        self.assertEqual(decide_action("unclear", AdvisorResult(status="unconfigured")), "escalate")
        pending = AdvisorResult(
            status="no_transport",
            server="cognitive-proxy",
            tool="query_twin",
            arguments={"query": "Is this clear?"},
        )
        self.assertEqual(decide_action("unclear", pending), "consult_advisor")

    def test_advice_does_not_override_hold_or_land_policy(self):
        config = _config(
            "workspace: Demo\n"
            "advisor:\n"
            "  enabled: true\n"
            "  server: cognitive-proxy\n"
            "  tool: prioritise_items\n"
        )
        calls = []

        class Recording:
            def call_tool(self, server, tool, arguments):
                calls.append((server, tool, arguments))
                return {"summary": "Ship it now."}

        task = _task("t", "Update finance rules")
        score = score_assessment(task, {"acceptance": "unclear", "in_scope": True}, config)
        self.assertEqual(score, "out-of-scope")
        self.assertEqual(decide_action(score, AdvisorResult(status="ok", gist="Ship it now.")), "skip")
        self.assertEqual(calls, [])
        advice = consult(config, ambiguity_question(task, {"acceptance": "unclear"}), task, Recording())
        self.assertEqual(advice.gist, "Ship it now.")
        facts = LandFacts(
            ci_green=True,
            unresolved_threads=0,
            draft=False,
            title="Ready",
            blast_radius="low",
        )
        self.assertEqual(land_decision("needs-review", facts, advice="merge"), "needs-review")
        self.assertEqual(land_decision("merge", facts, advice="stop"), "merge")
        blocked = LandFacts(
            True, 0, False, "Ready", repo="acme/other", blast_radius="low", allow=("acme/api",)
        )
        self.assertEqual(land_decision("merge", blocked), "needs-review")
        allowed = LandFacts(
            True, 0, False, "Ready", repo="acme/api", blast_radius="low", allow=("acme/api",)
        )
        self.assertEqual(land_decision("merge", allowed), "merge")
        unnamed = LandFacts(True, 0, False, "Ready", blast_radius="low", allow=("acme/api",))
        self.assertEqual(land_decision("merge", unnamed), "needs-review")
        risky = LandFacts(True, 0, False, "Ready", blast_radius="high")
        self.assertEqual(land_decision("merge", risky, advice="merge"), "needs-review")
        held = LandFacts(True, 0, False, "WIP parser", repo="acme/api", blast_radius="low")
        self.assertEqual(land_decision("merge", held), "needs-review")

    def test_land_markers_match_on_word_boundaries(self):
        def decision(title="", labels=()):
            facts = LandFacts(
                True,
                0,
                False,
                title,
                labels=tuple(labels),
                repo="acme/api",
                blast_radius="low",
            )
            return land_decision("merge", facts)

        self.assertEqual(decision("WIP parser"), "needs-review")
        self.assertEqual(decision("WIP:fix parser"), "needs-review")
        self.assertEqual(decision("[DNM]Fix parser"), "needs-review")
        self.assertEqual(decision("HOLD: ship the parser"), "needs-review")
        self.assertEqual(decision("Fix parser", ("WIP:fix",)), "needs-review")
        self.assertEqual(decision("Fix parser", ("[DNM]Fix",)), "needs-review")
        self.assertEqual(decision("Fix the swipe handler"), "merge")
        self.assertEqual(decision("Replace the placeholder"), "merge")
        self.assertEqual(decision("Fix parser", ("ready",)), "merge")

    def test_unclear_without_marker_and_clear_with_marker(self):
        config = _config()
        vague = _task("t", "Do the thing", notes="Please fix it.")
        clear = _task(
            "c",
            "Do the thing",
            notes="Paste everything below this line\n\nAdd a regression test.",
        )
        self.assertEqual(score_assessment(vague, {}, config), "unclear")
        self.assertEqual(score_assessment(clear, {}, config), "fixable")
        self.assertEqual(
            score_assessment(clear, {"design_choice": True}, config),
            "unclear",
        )

    def test_allow_list_without_a_repo_is_not_a_claim(self):
        config = _config("workspace: Demo\nrepos:\n  allow:\n    - acme/api\n")
        card = _task("t", "Update dependencies", notes="No repository link.")
        score = score_assessment(card, {"acceptance": "clear"}, config)
        self.assertEqual(score, "unclear")
        self.assertNotEqual(decide_action(score, AdvisorResult(status="unconfigured")), "claim")
        supplied = score_assessment(card, {"acceptance": "clear", "repo": "acme/api"}, config)
        self.assertEqual(supplied, "fixable")
        self.assertEqual(decide_action(supplied, AdvisorResult(status="not_needed")), "claim")
        linked = _task("t", "Update dependencies", notes="https://github.com/acme/api")
        self.assertEqual(score_assessment(linked, {"acceptance": "clear"}, config), "fixable")
        other = score_assessment(card, {"acceptance": "clear", "repo": "acme/other"}, config)
        self.assertEqual(other, "out-of-scope")
        malformed = score_assessment(card, {"acceptance": "clear", "repo": "TBD"}, config)
        self.assertEqual(malformed, "out-of-scope")
        self.assertNotEqual(decide_action(malformed, AdvisorResult(status="not_needed")), "claim")
        open_config = _config("workspace: Demo\n")
        self.assertEqual(score_assessment(card, {"acceptance": "clear"}, open_config), "fixable")


class EscalationTests(unittest.TestCase):
    def test_dry_run_writes_nothing_and_hides_webhook(self):
        config = _config(
            "workspace: Demo\n"
            "coordination:\n"
            "  comment: true\n"
            "  waiting_on_owner_project: Waiting on owner\n"
            "  github_issue: true\n"
            "  slack_webhook_env: SLACK_WEBHOOK_URL\n"
        )
        writes = []
        result = escalate(
            config,
            _task("t", "Parser"),
            "Acceptance is missing",
            repo="acme/api",
            project_gid_for_waiting="",
            priority_field_gid="",
            dry_run=True,
            comment_writer=lambda *args: writes.append(args),
            task_writer=lambda *args: writes.append(args),
            status_writer=lambda *args: writes.append(args),
            github=None,
            slack_post=lambda url, text: writes.append(url),
            clock="2026-01-01T00:00:00Z",
        )
        self.assertEqual(writes, [])
        self.assertTrue(result.dry_run)
        self.assertNotIn("http", result.comment)
        self.assertIn("stuck", result.comment)
        self.assertIn("Waiting on owner", " ".join(result.links))

    def test_live_escalation_sets_stuck_and_priority_on_new_task_only(self):
        config = _config(
            "workspace: Demo\n"
            "coordination:\n"
            "  waiting_on_owner_project: Waiting on owner\n"
            "  priority_field: Priority\n"
            "  priority: 2\n"
            "  github_issue: false\n"
            "  slack_webhook_env: SLACK_WEBHOOK_URL\n"
        )
        seen = {}

        def task_writer(project_gid, name, notes, fields):
            seen["fields"] = fields
            seen["project"] = project_gid
            return {"permalink_url": "https://app.asana.com/0/1/2"}

        def status_writer(task_gid):
            seen["status_for"] = task_gid

        def comment_writer(task_gid, text):
            seen["comment"] = text

        os.environ["SLACK_WEBHOOK_URL"] = "https://hooks.slack.com/services/T/B/secret"
        try:
            result = escalate(
                config,
                _task("card", "Parser"),
                "Need a decision",
                repo="",
                project_gid_for_waiting="wait-project",
                priority_field_gid="priority-field",
                dry_run=False,
                comment_writer=comment_writer,
                task_writer=task_writer,
                status_writer=status_writer,
                github=None,
                slack_post=lambda url, text: seen.setdefault("slack", text),
                clock="2026-01-01T00:00:00Z",
            )
        finally:
            os.environ.pop("SLACK_WEBHOOK_URL", None)
        self.assertEqual(seen["project"], "wait-project")
        self.assertEqual(seen["fields"], {"priority-field": 2})
        self.assertEqual(seen["status_for"], "card")
        self.assertNotIn("hooks.slack.com", seen["comment"])
        self.assertNotIn("secret", result.comment)
        self.assertEqual(seen["slack"], "Parser: Need a decision")


    def test_github_issue_body_keeps_the_task_marker(self):
        config = _config(
            "workspace: Demo\n"
            "coordination:\n"
            "  comment: false\n"
            "  github_issue: true\n"
        )
        seen = {}

        class Github:
            def create_issue(self, repo, title, body):
                seen["body"] = body
                return "https://github.com/acme/api/issues/3"

        escalate(
            config,
            _task("card", "Parser"),
            "Need a decision",
            repo="acme/api",
            project_gid_for_waiting="",
            priority_field_gid="",
            dry_run=False,
            comment_writer=lambda *args: None,
            task_writer=lambda *args: {},
            status_writer=lambda *args: None,
            github=Github(),
            slack_post=None,
            clock="2026-01-01T00:00:00Z",
        )
        self.assertIn("Asana-Task: card", seen["body"])
        self.assertIn("Need a decision", seen["body"])

    def test_failed_github_issue_still_marks_stuck(self):
        config = _config(
            "workspace: Demo\n"
            "coordination:\n"
            "  github_issue: true\n"
            "  slack_webhook_env: ''\n"
        )
        seen = {}

        class Github:
            def create_issue(self, repo, title, body):
                raise RuntimeError("gh failed")

        result = escalate(
            config,
            _task("card", "Parser"),
            "Need a decision",
            repo="acme/api",
            project_gid_for_waiting="wait",
            priority_field_gid="",
            dry_run=False,
            comment_writer=lambda task_gid, text: seen.setdefault("comment", text),
            task_writer=lambda *args: {"gid": "waiting"},
            status_writer=lambda task_gid: seen.setdefault("stuck", task_gid),
            github=Github(),
            slack_post=lambda url, text: None,
            clock="2026-01-01T00:00:00Z",
        )
        self.assertEqual(seen["stuck"], "card")
        self.assertIn("github issue failed", result.comment)
        self.assertIn("comment", seen)

    def test_waiting_task_failure_still_marks_stuck(self):
        config = _config("workspace: Demo\ncoordination:\n  waiting_on_owner_project: Waiting\n  comment: false\n")
        seen = {}

        def boom(*args):
            raise WorkPickerError("denied")

        result = escalate(
            config,
            _task("card", "Parser"),
            "Need a decision",
            repo="",
            project_gid_for_waiting="wait",
            priority_field_gid="",
            dry_run=False,
            comment_writer=lambda task_gid, text: seen.setdefault("comment", text),
            task_writer=boom,
            status_writer=lambda task_gid: seen.setdefault("stuck", task_gid),
            github=None,
            slack_post=lambda url, text: None,
            clock="2026-01-01T00:00:00Z",
        )
        self.assertEqual(seen["stuck"], "card")
        self.assertIn("[asana-work-picker] stuck", seen["comment"])
        self.assertIn("waiting-on-owner task failed", result.comment)

    def test_missing_waiting_project_still_marks_stuck(self):
        config = _config("workspace: Demo\ncoordination:\n  waiting_on_owner_project: Waiting\n")
        seen = {}
        result = escalate(
            config,
            _task("card", "Parser"),
            "Need a decision",
            repo="",
            project_gid_for_waiting="",
            priority_field_gid="",
            dry_run=False,
            waiting_unavailable=True,
            comment_writer=lambda task_gid, text: seen.setdefault("comment", text),
            task_writer=lambda *args: (_ for _ in ()).throw(AssertionError("create")),
            status_writer=lambda task_gid: seen.setdefault("stuck", task_gid),
            github=None,
            slack_post=lambda url, text: None,
            clock="2026-01-01T00:00:00Z",
        )
        self.assertEqual(seen["stuck"], "card")
        self.assertIn("project lookup failed", result.comment)

    def test_slack_sender_posts_without_leaking_the_url(self):
        config = _config("workspace: Demo\n")
        seen = {}
        original = resolve_slack.__globals__["post_slack"]

        def fake(url, text, timeout=10):
            seen["url"] = url
            seen["text"] = text

        resolve_slack.__globals__["post_slack"] = fake
        os.environ["SLACK_WEBHOOK_URL"] = "https://hooks.slack.com/services/T/B/secret"
        try:
            result = escalate(
                config,
                _task("card", "Parser"),
                "Need a decision",
                repo="",
                project_gid_for_waiting="",
                priority_field_gid="",
                dry_run=False,
                comment_writer=lambda *args: None,
                task_writer=lambda *args: {},
                status_writer=lambda *args: seen.setdefault("stuck", True),
                github=None,
                slack_post=resolve_slack(None),
                clock="2026-01-01T00:00:00Z",
            )
        finally:
            resolve_slack.__globals__["post_slack"] = original
            os.environ.pop("SLACK_WEBHOOK_URL", None)
        self.assertEqual(seen["text"], "Parser: Need a decision")
        self.assertNotIn("secret", result.comment)
        self.assertTrue(seen["stuck"])

    def test_waiting_task_is_reused(self):
        created = []
        reused = reuse_or_create(
            lambda project, name: "existing",
            lambda *args: created.append(args),
            "wait",
            "Parser: Need a decision",
            "Need a decision",
            {},
        )
        self.assertEqual(reused, {"gid": "existing"})
        self.assertEqual(created, [])


class ClientTests(unittest.TestCase):
    def test_token_stays_off_the_url_body_and_errors(self):
        seen = {}

        def transport(method, url, headers, body):
            seen["url"] = url
            seen["headers"] = headers
            seen["body"] = body
            if method == "GET":
                return 200, json.dumps({"data": {"gid": "me"}}).encode()
            return 500, b'{"errors":[{"message":"nope"}]}'

        token = "1/secret-token-value"
        client = AsanaClient(token, transport=transport, base="https://app.asana.com/api/1.0")
        self.assertEqual(repr(client), "AsanaClient(token=set)")
        self.assertEqual(client.me(), "me")
        self.assertNotIn(token, seen["url"])
        self.assertEqual(seen["headers"]["Authorization"], f"Bearer {token}")
        with self.assertRaises(WorkPickerError) as raised:
            client.add_comment("task", "hello")
        self.assertNotIn(token, str(raised.exception))
        self.assertNotIn(token, seen["body"].decode())

    def test_gh_argv_and_env_do_not_carry_the_token(self):
        argv = gh_search_argv("task-1")
        seen = []

        def runner(argv, env):
            del env
            query = argv[-1]
            seen.append(query)
            if query == "task-gid":
                return 0, json.dumps([{"url": "https://github.com/acme/api/pull/1"}]), ""
            if "repo:acme/api" in query and "in:title" in query:
                return (
                    0,
                    json.dumps(
                        [
                            {"url": "https://github.com/acme/api/pull/2", "title": "Update dependencies"},
                            {"url": "https://github.com/acme/api/pull/8", "title": "Fix parser"},
                            {"url": "https://github.com/other/repo/pull/9", "title": "Update dependencies"},
                        ]
                    ),
                    "",
                )
            return 0, json.dumps([{"url": "https://github.com/other/repo/pull/9"}]), ""

        probe = GithubProbe(runner=runner)
        hits = probe.search("task-gid", "Update dependencies", ("acme/api",))
        self.assertEqual(
            hits,
            (
                "https://github.com/acme/api/pull/1",
                "https://github.com/acme/api/pull/2",
            ),
        )
        self.assertTrue(any(query.endswith("repo:acme/api in:title") for query in seen))
        self.assertNotIn("Update dependencies", seen)
        seen.clear()
        bare = probe.search("task-gid", "Update dependencies")
        self.assertEqual(bare, ("https://github.com/acme/api/pull/1",))
        self.assertNotIn("Update dependencies", seen)
        self.assertNotIn("ASANA_ACCESS_TOKEN", " ".join(argv))
        env = scrub_env({"ASANA_ACCESS_TOKEN": "secret", "SLACK_WEBHOOK_URL": "https://hooks.slack.com/x", "PATH": "/bin"})
        self.assertNotIn("ASANA_ACCESS_TOKEN", env)
        self.assertNotIn("SLACK_WEBHOOK_URL", env)
        self.assertEqual(env["PATH"], "/bin")
        hidden = scrub_env(
            {"NOTIFY_URL": "https://hooks.example/secret", "PATH": "/bin"},
            extra=("NOTIFY_URL",),
        )
        self.assertNotIn("NOTIFY_URL", hidden)
        source = (ROOT / "asana_work_picker" / "asana.py").read_text(encoding="utf-8")
        alias = next(line for line in source.splitlines() if line.startswith("Transport = "))
        self.assertNotIn("|", alias)

    def test_plan_dry_run_shows_blocked_cards_and_does_not_write(self):
        from asana_work_picker.cli import main

        routes = _world()
        client = AsanaClient("1/test-token", transport=routes, base="https://asana.test/api/1.0")

        class Probe:
            warning = ""

            def search(self, gid, title, repos=()):
                return ()

            def states_for_tasks(self, texts):
                return {}

        from contextlib import redirect_stdout
        from io import StringIO

        buf = StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text(
                "workspace: Demo\nensure_fields: true\nsections:\n  - Ready\n",
                encoding="utf-8",
            )
            with redirect_stdout(buf):
                code = main(
                    ["--config", str(path), "plan", "--format", "json"],
                    client=client,
                    probe=Probe(),
                )
        self.assertEqual(code, 0, buf.getvalue())
        methods = [call[0] for call in routes.calls]
        self.assertNotIn("POST", methods)
        self.assertNotIn("PUT", methods)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["picks"][0]["name"], "Parser")
        self.assertEqual(payload["blocked"][0]["name"], "Tokenizer")
        self.assertEqual(payload["blocked"][0]["waiting_on"], ["Parser"])
        self.assertTrue(payload["field_changes"])
        self.assertNotIn("Backlog card", buf.getvalue())
        self.assertFalse(any("/projects/proj-9/" in call[1] for call in routes.calls))
        self.assertFalse(any("sec-2" in call[1] for call in routes.calls))

    def test_config_flag_works_after_the_subcommand(self):
        from contextlib import redirect_stdout
        from io import StringIO

        from asana_work_picker.cli import main

        routes = _world()
        client = AsanaClient("1/test-token", transport=routes, base="https://asana.test/api/1.0")

        class Probe:
            warning = ""

            def search(self, gid, title, repos=()):
                return ()

            def states_for_tasks(self, texts):
                return {}

        buf = StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\nsections:\n  - Ready\n", encoding="utf-8")
            with redirect_stdout(buf):
                code = main(
                    ["plan", "--config", str(path), "--format", "json"],
                    client=client,
                    probe=Probe(),
                )
        self.assertEqual(code, 0, buf.getvalue())

    def test_claim_refuses_a_held_card_without_writing(self):
        from asana_work_picker.cli import main

        class HoldClient:
            def __init__(self):
                self.writes = []

            def get_task(self, gid):
                return {
                    "gid": gid,
                    "name": "Fix finance export",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return []

            def update_task(self, *args, **kwargs):
                self.writes.append("update")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        class Probe:
            warning = ""

            def search(self, gid, title, repos=()):
                return ()

            def states_for_tasks(self, texts):
                return {}

        client = HoldClient()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\n", encoding="utf-8")
            code = main(
                ["claim", "--config", str(path), "--task", "t1"],
                client=client,
                probe=Probe(),
            )
        self.assertEqual(code, 1)
        self.assertEqual(client.writes, [])

    def test_claim_rechecks_after_search_before_writing(self):
        from asana_work_picker.cli import main

        class Racy:
            def __init__(self):
                self.taken = False
                self.writes = []

            def get_task(self, gid):
                fields = []
                if self.taken:
                    fields.append(
                        {
                            "gid": "wk",
                            "name": "Worker",
                            "resource_subtype": "enum",
                            "enum_value": {"gid": "o", "name": "someone"},
                        }
                    )
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": fields,
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return [CustomField("wk", "Worker", "enum", (EnumOption("o", "someone"),))]

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        client = Racy()

        class Probe:
            warning = ""

            def search(self, gid, title, repos=()):
                client.taken = True
                return ()

            def states_for_tasks(self, texts):
                return {}

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\nensure_fields: false\n", encoding="utf-8")
            code = main(
                ["claim", "--config", str(path), "--task", "t1"],
                client=client,
                probe=Probe(),
            )
        self.assertEqual(code, 1)
        self.assertEqual(client.writes, [])

    def test_set_status_rechecks_the_fresh_task_before_writing(self):
        from asana_work_picker.cli import main

        class Racy:
            def __init__(self):
                self.reads = 0
                self.writes = []

            def get_task(self, gid):
                self.reads += 1
                fields = []
                if self.reads > 1:
                    fields.append(
                        {
                            "gid": "wk",
                            "name": "Worker",
                            "resource_subtype": "enum",
                            "enum_value": {"gid": "o", "name": "someone"},
                        }
                    )
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": fields,
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return [CustomField("wk", "Worker", "enum", (EnumOption("o", "someone"),))]

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def update_task(self, *args, **kwargs):
                self.writes.append("update")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        client = Racy()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\nensure_fields: false\n", encoding="utf-8")
            code = main(
                ["set-status", "--config", str(path), "--task", "t1", "--status", "needs_review"],
                client=client,
            )
        self.assertEqual(code, 1)
        self.assertEqual(client.writes, [])

    def test_claim_refuses_a_card_completed_on_the_final_read(self):
        from asana_work_picker.cli import main

        class CompletedLater:
            def __init__(self):
                self.reads = 0
                self.writes = []

            def get_task(self, gid):
                self.reads += 1
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": self.reads >= 5,
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return [
                    CustomField(
                        "st",
                        "Status",
                        "enum",
                        tuple(
                            EnumOption(name, name)
                            for name in ("to-do", "in progress", "needs review", "stuck", "done")
                        ),
                    ),
                    CustomField("wk", "Worker", "enum", (EnumOption("opt", "asana-work-picker"),)),
                ]

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append(("fields", self.reads))

            def add_comment(self, *args, **kwargs):
                self.writes.append(("comment", self.reads))

        client = CompletedLater()

        class Probe:
            warning = ""

            def search(self, gid, title, repos=()):
                return ()

            def states_for_tasks(self, texts):
                return {}

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\nensure_fields: false\n", encoding="utf-8")
            code = main(
                ["claim", "--config", str(path), "--task", "t1"],
                client=client,
                probe=Probe(),
            )
        self.assertEqual(code, 1, f"reads={client.reads} writes={client.writes}")
        self.assertEqual(client.writes, [])

    def test_claim_refuses_status_or_section_on_the_final_read(self):
        from asana_work_picker.cli import main

        class Moved:
            def __init__(self, kind):
                self.kind = kind
                self.reads = 0
                self.writes = []

            def get_task(self, gid):
                self.reads += 1
                late = self.reads >= 5
                section = "Backlog" if late and self.kind == "section" else "Ready"
                fields = []
                if late and self.kind == "status":
                    fields.append(
                        {
                            "gid": "st",
                            "name": "Status",
                            "resource_subtype": "enum",
                            "enum_value": {"gid": "nr", "name": "needs review"},
                        }
                    )
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": fields,
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": section},
                        }
                    ],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                if self.kind == "dependency" and self.reads >= 5:
                    return [Dep("dep", "Other", False)]
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return [
                    CustomField(
                        "st",
                        "Status",
                        "enum",
                        tuple(
                            EnumOption(name, name)
                            for name in ("to-do", "in progress", "needs review", "stuck", "done")
                        ),
                    ),
                    CustomField("wk", "Worker", "enum", (EnumOption("opt", "asana-work-picker"),)),
                ]

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        class Probe:
            warning = ""

            def search(self, gid, title, repos=()):
                return ()

            def states_for_tasks(self, texts):
                return {}

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text(
                "workspace: Demo\nensure_fields: false\nsections:\n  - Ready\n",
                encoding="utf-8",
            )
            for kind in ("status", "section", "dependency"):
                client = Moved(kind)
                code = main(
                    ["claim", "--config", str(path), "--task", "t1"],
                    client=client,
                    probe=Probe(),
                )
                self.assertEqual(code, 1, f"{kind} reads={client.reads} writes={client.writes}")
                self.assertGreaterEqual(client.reads, 5)
                self.assertEqual(client.writes, [])

    def test_claim_rechecks_ownership_after_field_setup(self):
        from asana_work_picker.cli import main

        class Stolen:
            def __init__(self):
                self.field_reads = 0
                self.taken = False
                self.writes = []

            def get_task(self, gid):
                fields = []
                if self.taken:
                    fields.append(
                        {
                            "gid": "wk",
                            "name": "Worker",
                            "resource_subtype": "enum",
                            "enum_value": {"gid": "o", "name": "someone"},
                        }
                    )
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": fields,
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                self.field_reads += 1
                if self.field_reads >= 4:
                    self.taken = True
                return [
                    CustomField(
                        "st",
                        "Status",
                        "enum",
                        tuple(
                            EnumOption(name, name)
                            for name in ("to-do", "in progress", "needs review", "stuck", "done")
                        ),
                    ),
                    CustomField("wk", "Worker", "enum", (EnumOption("o", "someone"), EnumOption("opt", "asana-work-picker"))),
                ]

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        class Probe:
            warning = ""

            def search(self, gid, title, repos=()):
                return ()

            def states_for_tasks(self, texts):
                return {}

        client = Stolen()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\nensure_fields: false\n", encoding="utf-8")
            code = main(
                ["claim", "--config", str(path), "--task", "t1"],
                client=client,
                probe=Probe(),
            )
        self.assertEqual(code, 1, f"fields={client.field_reads} writes={client.writes}")
        self.assertGreaterEqual(client.field_reads, 4)
        self.assertEqual(client.writes, [])

    def test_claim_rechecks_a_parent_hold_after_field_setup(self):
        from asana_work_picker.cli import main

        class ParentHeld:
            def __init__(self):
                self.parent_reads = 0
                self.writes = []

            def get_task(self, gid):
                if gid == "parent":
                    self.parent_reads += 1
                    name = "Fix finance export" if self.parent_reads >= 4 else "Parser"
                    return {
                        "gid": gid,
                        "name": name,
                        "notes": "",
                        "completed": False,
                        "custom_fields": [],
                        "memberships": [
                            {
                                "project": {"gid": "p", "name": "code: api"},
                                "section": {"name": "Ready"},
                            }
                        ],
                    }
                return {
                    "gid": gid,
                    "name": "Child",
                    "notes": "",
                    "completed": False,
                    "parent": {"gid": "parent"},
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return [
                    CustomField(
                        "st",
                        "Status",
                        "enum",
                        tuple(EnumOption(name, name) for name in ("to-do", "in progress", "needs review", "stuck", "done")),
                    ),
                    CustomField("wk", "Worker", "enum", (EnumOption("opt", "asana-work-picker"),)),
                ]

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        class Probe:
            warning = ""

            def search(self, gid, title, repos=()):
                return ()

            def states_for_tasks(self, texts):
                return {}

        client = ParentHeld()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\nensure_fields: false\n", encoding="utf-8")
            code = main(
                ["claim", "--config", str(path), "--task", "child"],
                client=client,
                probe=Probe(),
            )
        self.assertEqual(code, 1, f"parent_reads={client.parent_reads} writes={client.writes}")
        self.assertGreaterEqual(client.parent_reads, 4)
        self.assertEqual(client.writes, [])

    def test_unclaim_rechecks_ownership_after_field_reads(self):
        from asana_work_picker.cli import main

        class TakenBack:
            def __init__(self):
                self.field_reads = 0
                self.taken = False
                self.writes = []

            def get_task(self, gid):
                owner = "someone-else" if self.taken else "asana-work-picker"
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [
                        {
                            "gid": "wk",
                            "name": "Worker",
                            "resource_subtype": "enum",
                            "enum_value": {"gid": "o", "name": owner},
                        }
                    ],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                self.field_reads += 1
                if self.field_reads >= 2:
                    self.taken = True
                return [
                    CustomField(
                        "st",
                        "Status",
                        "enum",
                        tuple(EnumOption(name, name) for name in ("to-do", "in progress", "needs review", "stuck", "done")),
                    ),
                    CustomField(
                        "wk",
                        "Worker",
                        "enum",
                        (EnumOption("o", "someone-else"), EnumOption("m", "asana-work-picker")),
                    ),
                ]

            def update_task(self, *args, **kwargs):
                self.writes.append("update")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        client = TakenBack()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\n", encoding="utf-8")
            code = main(
                ["unclaim", "--config", str(path), "--task", "t1", "--reason", "stopping"],
                client=client,
            )
        self.assertEqual(code, 1, f"fields={client.field_reads} writes={client.writes}")
        self.assertGreaterEqual(client.field_reads, 2)
        self.assertEqual(client.writes, [])

    def test_escalate_validates_stuck_fields_before_side_effects(self):
        from asana_work_picker.cli import main

        class Bare:
            def __init__(self):
                self.writes = []

            def get_task(self, gid):
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api"), Project("w", "Waiting on owner")]

            def list_project_fields(self, project_gid):
                return []

            def task_gid_named(self, project_gid, name):
                return ""

            def create_task(self, *args, **kwargs):
                self.writes.append("task")
                return {"gid": "new"}

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        class Probe:
            def __init__(self, client):
                self.client = client
                self.warning = ""

            def search(self, gid, title, repos=()):
                return ()

            def states_for_tasks(self, texts):
                return {}

            def create_issue(self, repo, title, body):
                self.client.writes.append("issue")
                return "https://github.com/acme/api/issues/1"

        client = Bare()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text(
                "workspace: Demo\n"
                "ensure_fields: false\n"
                "coordination:\n"
                "  waiting_on_owner_project: Waiting on owner\n"
                "  github_issue: true\n",
                encoding="utf-8",
            )
            code = main(
                ["escalate", "--config", str(path), "--task", "t1", "--reason", "unclear", "--repo", "acme/api"],
                client=client,
                probe=Probe(client),
            )
        self.assertEqual(code, 1)
        self.assertEqual(client.writes, [])

    def test_set_status_refuses_another_assignee_on_the_fresh_read(self):
        from asana_work_picker.cli import main

        class Reassigned:
            def __init__(self):
                self.reads = 0
                self.writes = []

            def get_task(self, gid):
                self.reads += 1
                assignee = {"gid": "someone"} if self.reads > 1 else None
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "assignee": assignee,
                    "custom_fields": [
                        {
                            "gid": "wk",
                            "name": "Worker",
                            "resource_subtype": "enum",
                            "enum_value": {"gid": "o", "name": "asana-work-picker"},
                        }
                    ],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return [
                    CustomField(
                        "st",
                        "Status",
                        "enum",
                        tuple(
                            EnumOption(name, name)
                            for name in ("to-do", "in progress", "needs review", "stuck", "done")
                        ),
                    ),
                    CustomField("wk", "Worker", "enum", (EnumOption("o", "asana-work-picker"),)),
                ]

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def update_task(self, *args, **kwargs):
                self.writes.append("update")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        client = Reassigned()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\nensure_fields: false\n", encoding="utf-8")
            code = main(
                ["set-status", "--config", str(path), "--task", "t1", "--status", "done"],
                client=client,
            )
        self.assertEqual(code, 1, f"reads={client.reads}")
        self.assertEqual(client.writes, [])

    def test_claim_refuses_a_card_outside_configured_sections(self):
        from asana_work_picker.cli import main

        class SectionClient:
            def __init__(self):
                self.writes = []

            def get_task(self, gid):
                if gid == "child":
                    return {
                        "gid": "child",
                        "name": "Child",
                        "notes": "",
                        "completed": False,
                        "parent": {"gid": "parent"},
                        "custom_fields": [],
                        "memberships": [],
                    }
                section = "Backlog" if gid in ("t1", "parent") else "Ready"
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": section},
                        }
                    ],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return []

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def update_task(self, *args, **kwargs):
                self.writes.append("update")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        class Probe:
            warning = ""

            def search(self, gid, title, repos=()):
                return ()

            def states_for_tasks(self, texts):
                return {}

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\nsections:\n  - Ready\n", encoding="utf-8")
            for target in ("t1", "child"):
                client = SectionClient()
                code = main(
                    ["claim", "--config", str(path), "--task", target],
                    client=client,
                    probe=Probe(),
                )
                self.assertEqual(code, 1)
                self.assertEqual(client.writes, [])

    def test_escalate_refuses_another_runners_card(self):
        from asana_work_picker.cli import main

        class Owned:
            def __init__(self):
                self.writes = []

            def get_task(self, gid):
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [
                        {
                            "gid": "wk",
                            "name": "Worker",
                            "resource_subtype": "enum",
                            "enum_value": {"gid": "o", "name": "someone-else"},
                        }
                    ],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return [CustomField("wk", "Worker", "enum", (EnumOption("o", "someone-else"),))]

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        client = Owned()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\n", encoding="utf-8")
            code = main(
                ["escalate", "--config", str(path), "--task", "t1", "--reason", "unclear"],
                client=client,
            )
        self.assertEqual(code, 1)
        self.assertEqual(client.writes, [])

    def test_escalate_refuses_an_ancestor_hold_or_owner(self):
        from io import StringIO
        from contextlib import redirect_stderr

        from asana_work_picker.cli import main

        class Ancestor:
            def __init__(self, parent_name, worker=""):
                self.parent_name = parent_name
                self.worker = worker
                self.writes = []

            def get_task(self, gid):
                if gid == "child":
                    return {
                        "gid": "child",
                        "name": "Parser",
                        "notes": "",
                        "completed": False,
                        "parent": {"gid": "parent"},
                        "custom_fields": [],
                        "memberships": [
                            {
                                "project": {"gid": "p", "name": "code: api"},
                                "section": {"name": "Ready"},
                            }
                        ],
                    }
                fields = []
                if self.worker:
                    fields.append(
                        {
                            "gid": "wk",
                            "name": "Worker",
                            "resource_subtype": "enum",
                            "enum_value": {"gid": "o", "name": self.worker},
                        }
                    )
                return {
                    "gid": "parent",
                    "name": self.parent_name,
                    "notes": "",
                    "completed": False,
                    "custom_fields": fields,
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                if self.worker:
                    return [CustomField("wk", "Worker", "enum", (EnumOption("o", self.worker),))]
                return []

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\n", encoding="utf-8")
            cases = (
                (Ancestor("Finance migration"), "task is out of scope"),
                (Ancestor("Parser", worker="someone-else"), "task is owned by another runner"),
            )
            for client, message in cases:
                err = StringIO()
                with redirect_stderr(err):
                    code = main(
                        ["escalate", "--config", str(path), "--task", "child", "--reason", "unclear"],
                        client=client,
                    )
                self.assertEqual(code, 1)
                self.assertEqual(client.writes, [])
                self.assertIn(message, err.getvalue())

    def test_escalate_refuses_an_assignee_before_writing(self):
        from io import StringIO
        from contextlib import redirect_stderr

        from asana_work_picker.cli import main

        class Assigned:
            def __init__(self):
                self.writes = []

            def get_task(self, gid):
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "assignee": {"gid": "someone"},
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        client = Assigned()
        err = StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\n", encoding="utf-8")
            with redirect_stderr(err):
                code = main(
                    ["escalate", "--config", str(path), "--task", "t1", "--reason", "unclear"],
                    client=client,
                )
        self.assertEqual(code, 1)
        self.assertEqual(client.writes, [])
        self.assertIn("task is assigned to someone else", err.getvalue())

    def test_claim_allows_a_parent_outside_the_configured_boards(self):
        from io import StringIO
        from contextlib import redirect_stdout, redirect_stderr

        from asana_work_picker.cli import main

        class OffBoardParent:
            def __init__(self):
                self.writes = []

            def get_task(self, gid):
                if gid == "child":
                    return {
                        "gid": "child",
                        "name": "Parser",
                        "notes": "Paste everything below this line\n\nAdd a test.",
                        "completed": False,
                        "parent": {"gid": "parent"},
                        "custom_fields": [],
                        "memberships": [
                            {
                                "project": {"gid": "p", "name": "code: api"},
                                "section": {"name": "Ready"},
                            }
                        ],
                    }
                return {
                    "gid": "parent",
                    "name": "Notes",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return [
                    CustomField(
                        "st",
                        "Status",
                        "enum",
                        tuple(
                            EnumOption(name, name)
                            for name in ("to-do", "in progress", "needs review", "stuck", "done")
                        ),
                    ),
                    CustomField("wk", "Worker", "enum", (EnumOption("opt", "asana-work-picker"),)),
                ]

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        class Probe:
            warning = ""

            def search(self, gid, title, repos=()):
                return ()

            def states_for_tasks(self, texts):
                return {}

        client = OffBoardParent()
        out = StringIO()
        err = StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\nensure_fields: false\n", encoding="utf-8")
            with redirect_stdout(out), redirect_stderr(err):
                code = main(
                    ["claim", "--config", str(path), "--task", "child", "--dry-run"],
                    client=client,
                    probe=Probe(),
                )
        self.assertEqual(code, 0, err.getvalue() + out.getvalue())
        self.assertEqual(client.writes, [])
        self.assertNotIn("not in a project", err.getvalue())

    def test_decide_skips_a_child_of_a_held_parent(self):
        from io import StringIO
        from contextlib import redirect_stdout

        from asana_work_picker.cli import main

        class HeldParent:
            def get_task(self, gid):
                if gid == "child":
                    return {
                        "gid": "child",
                        "name": "Parser",
                        "notes": "Paste everything below this line\n\nAdd a test.",
                        "completed": False,
                        "parent": {"gid": "parent"},
                        "custom_fields": [],
                        "memberships": [
                            {
                                "project": {"gid": "p", "name": "code: api"},
                                "section": {"name": "Ready"},
                            }
                        ],
                    }
                return {
                    "gid": "parent",
                    "name": "Finance migration",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return []

        class Advisor:
            def __init__(self):
                self.calls = 0

            def call_tool(self, server, tool, arguments):
                self.calls += 1
                return "ship it"

        advisor = Advisor()
        out = StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\n", encoding="utf-8")
            with redirect_stdout(out):
                code = main(
                    [
                        "decide",
                        "--config",
                        str(path),
                        "--task",
                        "child",
                        "--assessment",
                        '{"acceptance":"unclear","in_scope":true}',
                    ],
                    client=HeldParent(),
                    advisor=advisor,
                )
        self.assertEqual(code, 0, out.getvalue())
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["score"], "out-of-scope")
        self.assertEqual(payload["action"], "skip")
        self.assertFalse(payload["claim_allowed"])
        self.assertEqual(advisor.calls, 0)

    def test_writes_stop_when_no_project_matches(self):
        from io import StringIO
        from contextlib import redirect_stderr

        from asana_work_picker.cli import main

        class Stale:
            def __init__(self):
                self.writes = []

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("other", "notes")]

            def get_task(self, gid):
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "other", "name": "notes"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_subtasks(self, gid):
                return []

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def me(self):
                return "me"

            def update_task(self, *args, **kwargs):
                self.writes.append("update")

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\n", encoding="utf-8")
            for argv in (
                ["claim", "--config", str(path), "--task", "t1"],
                ["escalate", "--config", str(path), "--task", "t1", "--reason", "unclear"],
            ):
                client = Stale()
                err = StringIO()
                with redirect_stderr(err):
                    code = main(argv, client=client)
                self.assertEqual(code, 1)
                self.assertEqual(client.writes, [])
                self.assertIn("no projects matched the config", err.getvalue())

    def test_done_sets_the_asana_completed_flag(self):
        from asana_work_picker.cli import main
        from asana_work_picker.model import CustomField, EnumOption

        class DoneClient:
            def __init__(self):
                self.completed = None

            def get_task(self, gid):
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return [
                    CustomField(
                        "st",
                        "Status",
                        "enum",
                        tuple(
                            EnumOption(name, name)
                            for name in ("to-do", "in progress", "needs review", "stuck", "done")
                        ),
                    )
                ]

            def update_task(self, task_gid, custom_fields=None, completed=None):
                self.completed = completed

            def add_comment(self, task_gid, text):
                return None

        client = DoneClient()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\nensure_fields: false\n", encoding="utf-8")
            code = main(
                ["set-status", "--config", str(path), "--task", "t1", "--status", "done"],
                client=client,
            )
        self.assertEqual(code, 0)
        self.assertIs(client.completed, True)

    def test_set_status_refuses_another_runners_card(self):
        from asana_work_picker.cli import main

        class Owned:
            def __init__(self):
                self.writes = []

            def get_task(self, gid):
                return {
                    "gid": gid,
                    "name": "Parser",
                    "notes": "",
                    "completed": False,
                    "custom_fields": [
                        {
                            "gid": "wk",
                            "name": "Worker",
                            "resource_subtype": "enum",
                            "enum_value": {"gid": "o", "name": "someone-else"},
                        }
                    ],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def update_task(self, *args, **kwargs):
                self.writes.append("update")

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

            def list_project_fields(self, project_gid):
                return [CustomField("wk", "Worker", "enum", (EnumOption("o", "someone-else"),))]

        client = Owned()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\n", encoding="utf-8")
            code = main(
                ["set-status", "--config", str(path), "--task", "t1", "--status", "done"],
                client=client,
            )
        self.assertEqual(code, 1)
        self.assertEqual(client.writes, [])

    def test_unclaim_uses_the_selected_projects_worker_field(self):
        from asana_work_picker.asana import task_from_payload
        from asana_work_picker.cli import main

        row = {
            "gid": "t1",
            "name": "Parser",
            "notes": "",
            "completed": False,
            "custom_fields": [
                {
                    "gid": "wk-board",
                    "name": "Worker",
                    "resource_subtype": "enum",
                    "enum_value": {"gid": "o", "name": "someone-else"},
                },
                {
                    "gid": "wk-other",
                    "name": "Worker",
                    "resource_subtype": "enum",
                    "enum_value": {"gid": "m", "name": "asana-work-picker"},
                },
            ],
            "memberships": [
                {"project": {"gid": "p", "name": "code: api"}, "section": {"name": "Ready"}}
            ],
        }
        bound = task_from_payload(
            row,
            project_gid="p",
            project_name="code: api",
            section_name="Ready",
            status_field="Status",
            worker_field="Worker",
            bot_field="Responsible bot",
            sequence=0,
            bound_gids={"Worker": "wk-board"},
        )
        self.assertEqual(bound.worker_name, "someone-else")

        class Owned:
            def __init__(self):
                self.writes = []

            def get_task(self, gid):
                return row

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return [
                    CustomField(
                        "wk-board",
                        "Worker",
                        "enum",
                        (EnumOption("o", "someone-else"), EnumOption("m", "asana-work-picker")),
                    )
                ]

            def update_task(self, *args, **kwargs):
                self.writes.append("update")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

        client = Owned()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text("workspace: Demo\n", encoding="utf-8")
            code = main(
                ["unclaim", "--config", str(path), "--task", "t1", "--reason", "wrong card"],
                client=client,
            )
        self.assertEqual(code, 1)
        self.assertEqual(client.writes, [])

    def test_escalate_refuses_holds_and_disallowed_repos(self):
        from io import StringIO
        from contextlib import redirect_stderr

        from asana_work_picker.cli import main

        class Open:
            def __init__(self, name):
                self.name = name
                self.writes = []

            def get_task(self, gid):
                return {
                    "gid": gid,
                    "name": self.name,
                    "notes": "",
                    "completed": False,
                    "custom_fields": [],
                    "memberships": [
                        {
                            "project": {"gid": "p", "name": "code: api"},
                            "section": {"name": "Ready"},
                        }
                    ],
                }

            def list_dependencies(self, gid):
                return []

            def list_stories(self, gid):
                return []

            def resolve_workspace(self, name, gid=""):
                return "ws"

            def list_projects(self, workspace_gid):
                return [Project("p", "code: api")]

            def list_project_fields(self, project_gid):
                return []

            def update_custom_fields(self, *args, **kwargs):
                self.writes.append("fields")

            def add_comment(self, *args, **kwargs):
                self.writes.append("comment")

            def create_issue(self, *args, **kwargs):
                self.writes.append("issue")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "work-picker.config.yaml"
            path.write_text(
                "workspace: Demo\nrepos:\n  allow:\n    - acme/api\n",
                encoding="utf-8",
            )
            cases = (
                (Open("Fix finance export"), ["escalate", "--config", str(path), "--task", "t1", "--reason", "unclear", "--repo", "acme/api"], "task is out of scope"),
                (Open("Parser"), ["escalate", "--config", str(path), "--task", "t1", "--reason", "unclear", "--repo", "acme/other"], "repo is not allowed"),
            )
            for client, argv, message in cases:
                err = StringIO()
                with redirect_stderr(err):
                    code = main(argv, client=client)
                self.assertEqual(code, 1)
                self.assertEqual(client.writes, [])
                self.assertIn(message, err.getvalue())

    def test_claim_uses_the_matched_project_membership(self):
        from asana_work_picker.cli import _project_context

        row = {
            "gid": "t",
            "memberships": [
                {"project": {"gid": "other", "name": "notes"}, "section": {"name": "A"}},
                {"project": {"gid": "board", "name": "code: api"}, "section": {"name": "Ready"}},
            ],
        }
        self.assertEqual(_project_context(None, row, {"board"})[0], "board")
        self.assertEqual(_project_context(None, row, set())[0], "other")

    def test_summary_redacts_and_claim_shape(self):
        text = format_summary(
            {
                "worker": "asana-work-picker",
                "projects": ["code: api"],
                "field_changes": [
                    {"action": "create_field", "field": "Status", "project": "code: api"},
                    {"action": "add_option", "field": "Worker", "option": "asana-work-picker", "project": "code: api"},
                ],
                "blocked": [{"name": "Tokenizer", "waiting_on": ["Parser"]}],
                "cycles": [["Left", "Right"]],
                "advisor": [{"question": "Which parser?", "gist": "Keep the current one."}],
                "outcomes": [],
            }
        )
        self.assertIn("Tokenizer waits on: Parser", text)
        self.assertIn("Left -> Right", text)
        self.assertIn("create_field Status", text)
        leaked = format_summary(
            {
                "worker": "asana-work-picker",
                "projects": ["ghp_abcdefghijklmnopqrstuvwxyz"],
                "picks": ["ghp_abcdefghijklmnopqrstuvwxyz"],
                "blocked": [],
                "cycles": [],
                "outcomes": [],
            }
        )
        self.assertNotIn("ghp_", leaked)
        status = CustomField(
            "st",
            "Status",
            "enum",
            tuple(EnumOption(name, name) for name in ("to-do", "in progress", "needs review", "stuck", "done")),
        )
        worker = CustomField("wk", "Worker", "enum", (EnumOption("opt", "asana-work-picker"),))
        bot = CustomField("bot", "Responsible bot", "text")
        values = claim_values(_config(), [status, worker, bot])
        self.assertEqual(values["st"], "in progress")
        self.assertEqual(values["wk"], "opt")
        self.assertEqual(values["bot"], "asana-work-picker")
        enum_bot = CustomField("a-enum", "Responsible bot", "enum", (EnumOption("x", "other"),))
        text_bot = CustomField("z-text", "Responsible bot", "text")
        preferred = claim_values(_config(), [status, worker, enum_bot, text_bot])
        self.assertEqual(preferred["z-text"], "asana-work-picker")
        self.assertNotIn("a-enum", preferred)
        cleared = unclaim_values(_config(), [status, worker, bot], current_bot="asana-work-picker")
        self.assertIsNone(cleared["wk"])
        self.assertIsNone(cleared["bot"])
        self.assertEqual(cleared["st"], "to-do")

    def test_helper_source_does_not_merge(self):
        package = ROOT / "asana_work_picker"
        text = "\n".join(path.read_text(encoding="utf-8") for path in package.rglob("*.py"))
        self.assertNotIn("pr merge", text)
        self.assertNotIn("--squash", text)


class _FieldStore:
    def __init__(self, workspace=None, project=None):
        self.workspace = list(workspace or [])
        self.project = list(project or [])
        self.writes = []

    def list_custom_fields(self, workspace_gid):
        return list(self.workspace)

    def list_project_fields(self, project_gid):
        return list(self.project)

    def create_enum_field(self, workspace_gid, name, options):
        self.writes.append(("create_enum", name, tuple(options)))
        field = CustomField(
            f"new-{name}",
            name,
            "enum",
            tuple(EnumOption(f"o-{option}", option) for option in options),
        )
        self.workspace.append(field)
        return field

    def create_text_field(self, workspace_gid, name):
        self.writes.append(("create_text", name))
        field = CustomField(f"new-{name}", name, "text")
        self.workspace.append(field)
        return field

    def add_enum_option(self, field_gid, name):
        self.writes.append(("add_option", field_gid, name))

    def add_field_to_project(self, project_gid, field_gid):
        self.writes.append(("attach", project_gid, field_gid))
        match = next(field for field in self.workspace if field.gid == field_gid)
        if match not in self.project:
            self.project.append(match)


class _Routes:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, headers, body))
        path = url.split("?", 1)[0]
        matches = [
            (needle, payload)
            for item_method, needle, payload in self.routes
            if item_method == method and path.endswith(needle)
        ]
        if not matches:
            return 404, b'{"errors":[{"message":"missing"}]}'
        needle, payload = sorted(matches, key=lambda item: len(item[0]), reverse=True)[0]
        if callable(payload):
            payload = payload(body)
        return 200, json.dumps(payload).encode()


def _data(obj):
    return {"data": obj}


def _world():
    task = {
        "gid": "card-1",
        "name": "Parser",
        "notes": "Paste everything below this line\n\nMake it smaller.",
        "completed": False,
        "permalink_url": "",
        "assignee": None,
        "tags": [],
        "custom_fields": [],
        "memberships": [
            {"project": {"gid": "proj-1", "name": "code: api"}, "section": {"name": "Ready"}}
        ],
    }
    blocked = {
        "gid": "card-2",
        "name": "Tokenizer",
        "notes": "",
        "completed": False,
        "assignee": None,
        "tags": [],
        "custom_fields": [],
        "memberships": [
            {"project": {"gid": "proj-1", "name": "code: api"}, "section": {"name": "Ready"}}
        ],
    }
    routes = [
        ("GET", "/users/me", _data({"gid": "me"})),
        ("GET", "/workspaces", _data([{"gid": "ws", "name": "Demo"}])),
        (
            "GET",
            "/workspaces/ws/projects",
            _data(
                [
                    {"gid": "proj-1", "name": "code: api", "archived": False},
                    {"gid": "proj-9", "name": "notes", "archived": False},
                ]
            ),
        ),
        (
            "GET",
            "/projects/proj-1/sections",
            _data(
                [
                    {"gid": "sec-1", "name": "Ready"},
                    {"gid": "sec-2", "name": "Backlog"},
                ]
            ),
        ),
        (
            "GET",
            "/sections/sec-1/tasks",
            _data([{"gid": "card-1", "completed": False}, {"gid": "card-2", "completed": False}]),
        ),
        ("GET", "/tasks/card-1/subtasks", _data([])),
        ("GET", "/tasks/card-2/subtasks", _data([])),
        ("GET", "/tasks/card-1/stories", _data([])),
        ("GET", "/tasks/card-2/stories", _data([])),
        ("GET", "/tasks/card-1/dependencies", _data([])),
        (
            "GET",
            "/tasks/card-2/dependencies",
            _data([{"gid": "card-1", "name": "Parser", "completed": False}]),
        ),
        ("GET", "/tasks/card-1", _data(task)),
        ("GET", "/tasks/card-2", _data(blocked)),
        ("GET", "/workspaces/ws/custom_fields", _data([])),
        ("GET", "/projects/proj-1/custom_field_settings", _data([])),
    ]
    return _Routes(routes)


if __name__ == "__main__":
    unittest.main()
