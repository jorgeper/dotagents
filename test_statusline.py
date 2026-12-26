import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parent / "statusline" / "statusline.py"


class Item(unittest.TestCase):
    """What the line says of an item's worktree. The item has no issue, so that GitHub is not asked."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        (self.root / "home").mkdir()
        self.env = dict(os.environ, HOME=str(self.root / "home"), USERPROFILE=str(self.root / "home"), GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="x", GIT_AUTHOR_EMAIL="x@example.com", GIT_COMMITTER_NAME="x", GIT_COMMITTER_EMAIL="x@example.com")
        self.env.pop("HC_TERMINAL_ID", None)
        self.main, self.item = self.root / "almanac", self.root / "footer"
        self.main.mkdir()
        self.git("init", "-q", "-b", "main")
        self.commit()
        self.git("branch", "goal/search")
        self.git("worktree", "add", "-q", "-b", "work/footer", str(self.item))

    def git(self, *args, cwd=None):
        subprocess.run(["git"] + list(args), cwd=str(cwd or self.main), env=self.env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def commit(self, cwd=None):
        self.git("commit", "-q", "--allow-empty", "-m", "x", cwd=cwd)

    def says(self):
        given = json.dumps({"workspace": {"current_dir": str(self.item)}, "model": {"display_name": "x"}}).encode("utf-8")
        done = subprocess.run([sys.executable, "-B", str(SCRIPT)], input=given, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        text = re.sub(r"\x1b\[[0-9;]*m", "", done.stdout.decode("utf-8"))
        return next((line for line in text.splitlines() if line.startswith("📍")), text)

    def test_an_item_lands_on_main(self):
        self.assertEqual(self.says().strip(), "📍 no commits yet")
        self.commit(self.item)
        self.assertEqual(self.says().strip(), "📍 1 commit · not landed")

    def test_an_item_of_a_goal_with_a_branch_lands_there(self):
        # The goal's branch has a commit that is not the item's, and that main has not.
        self.commit(self.item)
        self.git("branch", "-f", "goal/search", "work/footer")
        self.git("config", "branch.work/footer.dev-base", "goal/search")
        self.assertEqual(self.says().strip(), "📍 no commits yet")
        self.commit(self.item)
        self.assertEqual(self.says().strip(), "📍 1 commit · not landed on goal/search")
        self.git("branch", "-D", "goal/search")
        self.assertEqual(self.says().strip(), "📍 2 commits · not landed")


if __name__ == "__main__":
    unittest.main()
