"""What `conspire session-start` prints.

Each test builds a memory repo with a bare origin and a project in a
temporary directory, then runs conspire.py as the SessionStart hook
does. HOME points into the temporary directory, so nothing under the
real ~/.conspire or ~/.claude is read. Run:

    python3 -m unittest discover -s <conspire>/tests
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CONSPIRE = Path(__file__).resolve().parent.parent / "conspire.py"
QUIET = "Claude: no need to mention this."
SURFACE = "Claude: surface this block briefly in your first reply: "
RULES = "Memory rules for this store:"


class SessionStart(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.home = self.tmp / "home"
        self.repo = self.home / "memories"
        self.store = self.repo / "memory" / "proj"
        self.proj = self.tmp / "proj"
        self.store.mkdir(parents=True)
        self.proj.mkdir()
        self.env = {
            "PATH": os.environ["PATH"],
            "HOME": str(self.home),
            "CONSPIRE_MEMORY_REPO": str(self.repo),
            "CONSPIRE_MACHINE": "testbox",
            "CLAUDE_PROJECT_DIR": str(self.proj),
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CEILING_DIRECTORIES": str(self.tmp),
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
        }
        (self.repo / "memory-registry.tsv").write_text(
            "name\tremotes\tdecision\tdate\n", encoding="utf-8")
        self.memory("first", "A short description.")

    # ---- building blocks

    def git(self, *args, cwd=None):
        subprocess.run(["git", *args], cwd=str(cwd or self.repo), env=self.env,
                       check=True, capture_output=True, text=True)

    def memory(self, name, description):
        (self.store / f"{name}.md").write_text(
            f"---\nname: {name}\ndescription: {description}\n---\n\nbody\n",
            encoding="utf-8")

    def register(self):
        """What `conspire register` leaves in a project that opted in."""
        (self.proj / ".claude").mkdir()
        (self.proj / ".claude" / "settings.local.json").write_text(
            json.dumps({"autoMemoryDirectory": str(self.store)}), encoding="utf-8")

    def commit(self, origin=True):
        self.git("init", "--quiet", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "start")
        if origin:
            bare = self.tmp / "origin.git"
            self.git("init", "--quiet", "--bare", "-b", "main", str(bare), cwd=self.tmp)
            self.git("remote", "add", "origin", str(bare))
            self.git("push", "--quiet", "-u", "origin", "main")

    def run_hook(self):
        r = subprocess.run([sys.executable, str(CONSPIRE), "session-start"],
                           cwd=str(self.proj), env=self.env,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def surface_line(self, out):
        lines = [ln for ln in out.splitlines() if ln.startswith(SURFACE)]
        self.assertEqual(len(lines), 1, out)
        self.assertNotIn(QUIET, out)
        return lines[0]

    def assert_quiet(self, out):
        self.assertIn(QUIET, out)
        self.assertNotIn(SURFACE, out)

    # ---- all is well

    def test_all_is_well(self):
        self.register()
        self.commit()
        out = self.run_hook()
        self.assert_quiet(out)
        for line in ("  machine:  testbox",
                     f"  project:  {self.proj}",
                     "  sync:     in sync with origin",
                     "(1 files; all descriptions within 250 chars)",
                     "  index:    MEMORY.md 3/200 lines"):
            self.assertIn(line, out)
        self.assertIn("  memory:   VERSION CONTROLLED -> ", out)
        self.assertIn(RULES, out)
        self.assertIn("at most 250 characters", out)
        self.assertIn("`**Open:**`", out)
        self.assertIn("Ignore `inbox/`", out)
        self.assertIn("run `conspire sync`", out)
        self.assertNotIn("/memory-prune", out)

    def test_output_stays_short(self):
        self.register()
        self.commit()
        out = self.run_hook()
        self.assertLessEqual(len(out.splitlines()), 13, out)
        self.assertLess(len(out), 1200, out)

    def test_rules_state_the_stores_own_limit(self):
        self.register()
        (self.repo / "prune-limits.tsv").write_text(
            "default\t250\tx\nproj\t100\tx\n", encoding="utf-8")
        self.memory("second", "d" * 120)
        self.commit()
        out = self.run_hook()
        self.assertIn("at most 100 characters", out)
        self.assertIn("1 description over 100 chars", self.surface_line(out))

    def test_memory_repo_without_a_remote_is_not_a_problem(self):
        self.register()
        self.commit(origin=False)
        out = self.run_hook()
        self.assertIn("  sync:     no upstream tracking info", out)
        self.assert_quiet(out)

    def test_opted_out_project_is_quiet_and_gets_no_rules(self):
        with (self.repo / "memory-registry.tsv").open("a", encoding="utf-8") as fh:
            fh.write(f"proj\tpath:{self.proj}\tout\t2026-01-01\n")
        self.commit()
        out = self.run_hook()
        self.assertIn("  memory:   NOT VERSION CONTROLLED", out)
        self.assert_quiet(out)
        self.assertNotIn(RULES, out)

    def test_scratch_workspace_is_quiet(self):
        self.proj = (self.tmp / "Application Support" / "Claude"
                     / "scratch-workspaces" / "abc")
        self.proj.mkdir(parents=True)
        self.env["CLAUDE_PROJECT_DIR"] = str(self.proj)
        self.commit()
        out = self.run_hook()
        self.assertIn("  memory:   NOT VERSION CONTROLLED (scratch workspace)", out)
        self.assert_quiet(out)
        self.assertNotIn(RULES, out)

    # ---- each problem

    def test_unregistered_project(self):
        self.commit()
        out = self.run_hook()
        self.assertIn("  memory:   UNREGISTERED ", out)
        line = self.surface_line(out)
        self.assertIn("project unregistered.", line)
        self.assertIn("Ask the user: version-controlled memory, or opt out?", line)
        self.assertNotIn(RULES, out)
        self.assertNotIn("  index:", out)

    def test_project_registered_on_another_machine(self):
        with (self.repo / "memory-registry.tsv").open("a", encoding="utf-8") as fh:
            fh.write(f"proj\tpath:{self.proj}\tin\t2026-01-01\n")
        self.commit()
        out = self.run_hook()
        line = self.surface_line(out)
        self.assertIn("project unregistered on this machine.", line)
        self.assertIn("Ask the user:", line)
        self.assertNotIn(RULES, out)

    def test_ahead_of_origin(self):
        self.register()
        self.commit()
        self.git("remote", "set-url", "--push", "origin", str(self.tmp / "gone.git"))
        self.memory("second", "Written after the last push.")
        out = self.run_hook()
        self.assertIn("  sync:     ahead 1 / behind 0", out)
        self.assertIn("memory repo ahead 1 / behind 0 of origin.",
                      self.surface_line(out))
        self.assertIn(RULES, out)

    def test_origin_without_upstream(self):
        self.register()
        self.commit()
        self.git("branch", "--unset-upstream")
        out = self.run_hook()
        self.assertIn("memory repo branch has no upstream.", self.surface_line(out))

    def test_uncommitted_changes_left_by_a_failed_commit(self):
        self.register()
        self.commit()
        hooks = self.tmp / "hooks"
        hooks.mkdir()
        (hooks / "pre-commit").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        (hooks / "pre-commit").chmod(0o755)
        self.git("config", "core.hooksPath", str(hooks))
        self.memory("second", "The pre-commit hook refuses this.")
        out = self.run_hook()
        self.assertIn("uncommitted changes present", out)
        self.assertIn("memory repo has uncommitted changes.", self.surface_line(out))

    def test_description_over_limit(self):
        self.register()
        self.memory("second", "d" * 251)
        self.memory("third", "d" * 300)
        self.commit()
        line = self.surface_line(self.run_hook())
        self.assertIn("2 descriptions over 250 chars.", line)
        self.assertTrue(line.endswith("Suggest /memory-prune."), line)

    def test_description_at_limit_is_not_a_problem(self):
        self.register()
        self.memory("second", "d" * 250)
        self.commit()
        self.assert_quiet(self.run_hook())

    def index_of(self, n_lines):
        """A store whose generated index has n_lines lines (2 heading
        lines plus one per memory)."""
        self.register()
        for i in range(n_lines - 3):
            self.memory(f"m{i:03d}", "short")
        self.commit()
        return self.run_hook()

    def test_index_at_86_percent_is_not_a_problem(self):
        out = self.index_of(172)
        self.assertIn("MEMORY.md 172/200 lines (86%)", out)
        self.assert_quiet(out)

    def test_index_at_87_percent(self):
        out = self.index_of(174)
        self.assertIn("MEMORY.md 174/200 lines (87%)", out)
        line = self.surface_line(out)
        self.assertIn("index at 87% of the load limit.", line)
        self.assertTrue(line.endswith("Suggest /memory-prune."), line)

    def test_index_over_limit(self):
        out = self.index_of(210)
        self.assertIn("index at 105% of the load limit.", self.surface_line(out))

    def test_machine_tag_unset(self):
        self.register()
        self.commit()
        del self.env["CONSPIRE_MACHINE"]
        out = self.run_hook()
        self.assertIn("  machine:  UNSET (run: conspire bootstrap)", out)
        self.assertIn("machine tag unset.", self.surface_line(out))

    def test_several_problems_share_one_line(self):
        self.memory("second", "d" * 251)
        self.register()
        self.commit()
        self.git("remote", "set-url", "--push", "origin", str(self.tmp / "gone.git"))
        self.memory("third", "Written after the last push.")
        del self.env["CONSPIRE_MACHINE"]
        line = self.surface_line(self.run_hook())
        self.assertEqual(
            line,
            SURFACE + "machine tag unset; memory repo ahead 1 / behind 0 of origin; "
            "1 description over 250 chars. Suggest /memory-prune.")


if __name__ == "__main__":
    unittest.main()
