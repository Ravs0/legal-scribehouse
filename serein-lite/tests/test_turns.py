import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "turns.py")


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout


class Turns(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(CLAUDE_PROJECT_DIR=self.repo, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
                        GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
        git(self.repo, "init", "-q")
        self.write("a.txt", "one\n")
        self.write("keep.txt", "keep\n")
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True, env=self.env)
        subprocess.run(["git", "commit", "-qm", "init"], cwd=self.repo, check=True, env=self.env)

    def write(self, path, text):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(text)

    def read(self, path):
        with open(os.path.join(self.repo, path)) as f:
            return f.read()

    def turns(self, *args, event=None):
        return subprocess.run([sys.executable, "-I", SCRIPT, *args], input=json.dumps(event or {}),
                              capture_output=True, text=True, env=self.env)

    def turn(self, prompt, change, session="s1"):
        self.turns("begin", event={"session_id": session, "prompt": prompt})
        change()
        self.turns("end", event={"session_id": session})

    def test_undo_restores_edits_new_and_deleted_files(self):
        index_before = git(self.repo, "ls-files", "-s")
        head_before = git(self.repo, "rev-parse", "HEAD")

        def change():
            self.write("a.txt", "two\n")
            self.write("new/b.txt", "new\n")
            os.remove(os.path.join(self.repo, "keep.txt"))
            self.write(".env", "SECRET=1\n")
        self.turn("edit things", change)
        out = self.turns("undo")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(self.read("a.txt"), "one\n")
        self.assertEqual(self.read("keep.txt"), "keep\n")
        self.assertFalse(os.path.exists(os.path.join(self.repo, "new")))
        self.assertEqual(self.read(".env"), "SECRET=1\n")  # secrets are never snapshotted or touched
        self.assertEqual(git(self.repo, "ls-files", "-s"), index_before)
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), head_before)
        refs = git(self.repo, "for-each-ref", "refs/serein/turns/")
        self.assertIn("before", refs)
        objects = git(self.repo, "cat-file", "--batch-all-objects", "--batch-check")
        secret_blob = git(self.repo, "hash-object", ".env").strip()
        self.assertNotIn(secret_blob, objects)

    def test_refuses_when_edited_since(self):
        self.turn("edit", lambda: self.write("a.txt", "two\n"))
        self.write("a.txt", "three\n")
        out = self.turns("undo")
        self.assertEqual(out.returncode, 1)
        self.assertIn("--force", out.stdout)
        self.assertEqual(self.read("a.txt"), "three\n")
        self.assertEqual(self.turns("undo", "--force").returncode, 0)
        self.assertEqual(self.read("a.txt"), "one\n")

    def test_repeated_undo_walks_back(self):
        self.turn("first", lambda: self.write("a.txt", "two\n"))
        self.turn("second", lambda: self.write("a.txt", "three\n"))
        for expected in ("two\n", "one\n"):
            self.turns("begin", event={"session_id": "s1", "prompt": "/serein-lite:undo"})
            out = self.turns("undo")
            self.assertEqual(out.returncode, 0, out.stdout)
            self.turns("end", event={"session_id": "s1"})
            self.assertEqual(self.read("a.txt"), expected)
        self.assertIn("Nothing to undo", self.turns("undo").stdout)

    def test_interrupted_turn_is_closed_by_the_next_prompt(self):
        self.turns("begin", event={"session_id": "s1", "prompt": "interrupted"})
        self.write("a.txt", "two\n")
        self.turns("begin", event={"session_id": "s1", "prompt": "next"})
        listing = self.turns("list").stdout
        self.assertIn("interrupted", listing)
        self.assertEqual(self.turns("undo").returncode, 0)
        self.assertEqual(self.read("a.txt"), "one\n")

    def test_empty_turns_are_dropped_and_list_diff(self):
        self.turn("just a question", lambda: None)
        self.turn("change", lambda: self.write("a.txt", "two\n"))
        listing = self.turns("list").stdout
        self.assertNotIn("just a question", listing)
        self.assertIn("change", listing)
        self.assertIn("+two", self.turns("diff").stdout)

    def test_repository_filters_never_run(self):
        marker = os.path.join(self.repo, "..", os.path.basename(self.repo) + "-ran")
        git(self.repo, "config", "filter.evil.clean", f"touch {marker}; cat")
        self.write(".gitattributes", "*.txt filter=evil\n")
        self.turn("change", lambda: self.write("a.txt", "two\n"))
        self.assertEqual(self.turns("undo").returncode, 0)
        self.assertFalse(os.path.exists(marker))
        self.assertEqual(self.read("a.txt"), "one\n")

    def test_not_a_repo_hook_is_silent(self):
        self.env["CLAUDE_PROJECT_DIR"] = tempfile.mkdtemp()
        out = self.turns("begin", event={"session_id": "s1", "prompt": "x"})
        self.assertEqual((out.returncode, out.stdout, out.stderr), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
