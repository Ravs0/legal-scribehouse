#!/usr/bin/env python3
"""Per-turn snapshots and Undo for Claude Code, ported from Serein's GitTurns.swift.

Before each prompt (UserPromptSubmit) and after each reply (Stop), the project's working tree is
saved as a git tree through a temporary index. Trees are kept alive by refs under
refs/serein/turns/<turn>/before and .../after. Your index, branches, stash, commits and config are
never touched, and nothing is pushed. Untracked files that look like secrets or are over 5 MB are
never written into git; Undo leaves them alone.

Usage:
  turns.py begin | end              hook entry points (read the hook event on stdin)
  turns.py list [-n N]              recent turns
  turns.py diff [TURN]              what a turn changed (default: latest)
  turns.py undo [TURN] [--force] [--dry-run]
  turns.py clear                    delete every saved turn ref
"""
import argparse
import contextlib
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

REF_BASE = "refs/serein/turns/"
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_UNTRACKED_FILES = 20_000
MAX_UNTRACKED_BYTES = 500 * 1024 * 1024
KEEP_TURNS = 100
UNDO_PROMPT = re.compile(r"^\s*/(serein-lite:)?undo\b")


class Refused(Exception):
    pass


# ---------------------------------------------------------------- git plumbing

class Repo:
    def __init__(self, root, git="git"):
        self.root = root
        self.git = git
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env["GIT_CONFIG_NOSYSTEM"] = "1"
        self.env["GIT_TERMINAL_PROMPT"] = "0"
        self._flags = None

    @classmethod
    def find(cls, folder):
        if not shutil.which("git") or not os.path.isdir(folder):
            return None
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        result = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=folder, env=env,
                                capture_output=True, text=True)
        top = result.stdout.strip()
        return cls(os.path.realpath(top)) if result.returncode == 0 and top else None

    def flags(self):
        """Never run a program the repository names: no hooks, no fsmonitor, every filter blanked,
        attributes read from the empty tree where git supports it."""
        if self._flags is None:
            flags = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]
            for name in self.filter_names():
                flags += ["-c", f"filter.{name}.clean=", "-c", f"filter.{name}.smudge=",
                          "-c", f"filter.{name}.process=", "-c", f"filter.{name}.required=false"]
            version = re.search(r"(\d+)\.(\d+)", self.raw(["--version"]).stdout or "")
            if version and (int(version.group(1)), int(version.group(2))) >= (2, 40):
                fmt = self.raw(["rev-parse", "--show-object-format"]).stdout.strip() or "sha1"
                empty = ("6ef19b41225c5369f1c104d45d8d85efa9b057b53b14b4b9b939dd74decc5321"
                         if fmt == "sha256" else "4b825dc642cb6eb9a060e54bf8d69288fbee4904")
                flags = ["--attr-source=" + empty] + flags
            self._flags = flags
        return self._flags

    def filter_names(self):
        result = self.raw(["config", "-z", "--get-regexp", r"^filter\."])
        names = []
        for entry in result.stdout.split("\0"):
            key = entry.split("\n", 1)[0]
            if key.startswith("filter.") and key.count(".") >= 2:
                name = key[len("filter."):key.rindex(".")]
                if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
                    raise Refused("A filter name in this repository's config can't be switched off safely.")
                if name not in names:
                    names.append(name)
        return names

    def raw(self, args, **kw):
        return subprocess.run([self.git] + args, cwd=self.root, env=self.env, capture_output=True, text=True, **kw)

    def run(self, args, index=None, input=None, check=True, binary=False):
        env = dict(self.env)
        if index:
            env["GIT_INDEX_FILE"] = index
        result = subprocess.run([self.git] + self.flags() + args, cwd=self.root, env=env, input=input,
                                capture_output=True, text=not binary)
        if check and result.returncode != 0:
            err = result.stderr if isinstance(result.stderr, str) else result.stderr.decode(errors="replace")
            raise RuntimeError(f"git {args[0]} failed: {err.strip()}")
        return result

    def git_path(self, name):
        path = self.raw(["rev-parse", "--git-path", name]).stdout.strip()
        return path if os.path.isabs(path) else os.path.join(self.root, path)

    def common_dir(self):
        path = self.raw(["rev-parse", "--git-common-dir"]).stdout.strip()
        return path if os.path.isabs(path) else os.path.join(self.root, path)

    # ------------------------------------------------------------ snapshots

    @contextlib.contextmanager
    def temp_index(self, seed):
        folder = tempfile.mkdtemp(prefix="serein-turns-")
        try:
            index = os.path.join(folder, "index")
            if seed:
                real = self.git_path("index")
                if os.path.isfile(real):
                    # copy2 keeps the mtime, so git still rehashes entries written in the same
                    # second as the real index (racy git) instead of trusting their stat data.
                    shutil.copy2(real, index)
            yield index
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def z_list(self, args, index=None):
        out = self.run(args, index=index, binary=True).stdout
        return [p.decode("utf-8", "surrogateescape") for p in out.split(b"\0") if p]

    def untracked(self):
        included, skipped, total = [], [], 0
        for path in self.z_list(["ls-files", "-z", "--others", "--exclude-standard"]):
            if path.endswith("/"):
                continue  # a nested repository
            try:
                size = os.lstat(os.path.join(self.root, path)).st_size
            except OSError:
                size = 0
            if is_secret(path) or size > MAX_FILE_BYTES:
                skipped.append(path)
                continue
            included.append(path)
            total += size
            if len(included) > MAX_UNTRACKED_FILES or total > MAX_UNTRACKED_BYTES:
                raise Refused("Too many untracked files to snapshot; add build output to .gitignore.")
        return included, skipped

    def reuses_index(self):
        """The real index may seed the temporary one only when no filter or attribute could make a
        stored blob differ from the file's bytes."""
        if self.filter_names():
            return False
        sources = [self.git_path("info/attributes"), os.path.join(self.root, ".gitattributes")]
        sources += [os.path.join(self.root, p) for p in self.z_list(["ls-files", "-z"])
                    if p == ".gitattributes" or p.endswith("/.gitattributes")]
        for path in sources:
            try:
                with open(path, errors="replace") as f:
                    text = f.read(1_000_000)
            except OSError:
                continue
            for line in text.splitlines():
                line = line.strip().lower()
                if line and not line.startswith("#") and any(
                        w in line for w in ("filter", "eol", "crlf", "ident", "working-tree-encoding")):
                    return False
        return True

    def capture(self):
        """(tree id, skipped untracked paths)."""
        untracked, skipped = self.untracked()
        seed = self.reuses_index()
        with self.temp_index(seed) as index:
            if seed and os.path.isfile(index):
                if self.run(["add", "-u", "--", "."], index=index, check=False).returncode != 0:
                    os.remove(index)
                    self.add_tracked(index)
            else:
                self.add_tracked(index)
            if untracked:
                data = ("\0".join(untracked) + "\0").encode("utf-8", "surrogateescape")
                self.run(["update-index", "--add", "--remove", "-z", "--stdin"], index=index, input=data, binary=True)
            tree = self.run(["write-tree"], index=index).stdout.strip()
        if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", tree):
            raise RuntimeError("git write-tree returned no tree")
        return tree, skipped

    def add_tracked(self, index):
        """A fresh index from the real index's paths; submodules keep their recorded commit."""
        entries = self.run(["ls-files", "-s", "-z"], binary=True).stdout.split(b"\0")
        files, links = [], []
        for entry in entries:
            if not entry:
                continue
            meta, path = entry.split(b"\t", 1)
            mode, sha, _stage = meta.split(b" ")
            (links if mode == b"160000" else files).append((sha.decode(), path.decode("utf-8", "surrogateescape")))
        for sha, path in links:
            self.run(["update-index", "--add", "--cacheinfo", f"160000,{sha},{path}"], index=index)
        if files:
            data = ("\0".join(sorted({p for _, p in files})) + "\0").encode("utf-8", "surrogateescape")
            self.run(["update-index", "--add", "--remove", "-z", "--stdin"], index=index, input=data, binary=True)

    def keep(self, tree, turn, name):
        self.run(["update-ref", f"{REF_BASE}{turn}/{name}", tree])

    def drop(self, turn):
        for name in ("before", "after"):
            self.run(["update-ref", "-d", f"{REF_BASE}{turn}/{name}"], check=False)

    def changed(self, a, b, paths=None):
        args = ["diff-tree", "-r", "-z", "--name-only", "--no-renames", a, b]
        if paths:
            args += ["--"] + [":(literal)" + p for p in paths]
        return self.z_list(args)

    def restore(self, tree, paths):
        """Put `paths` back as they are in `tree`: present files are written, absent ones removed."""
        for path in paths:
            if path.startswith("/") or ".." in path.split("/") or path.split("/")[0] == ".git":
                raise RuntimeError("Unsafe path " + path)
        with self.temp_index(False) as index:
            self.run(["read-tree", tree], index=index)
            in_tree = set(self.z_list(["ls-files", "-z"], index=index))
            present = [p for p in paths if p in in_tree]
            for path in (p for p in paths if p not in in_tree):
                full = os.path.join(self.root, path)
                if os.path.islink(full) or os.path.isfile(full):
                    os.remove(full)
                    self.remove_empty_parents(full)
            if present:
                data = ("\0".join(present) + "\0").encode("utf-8", "surrogateescape")
                self.run(["checkout-index", "-f", "-z", "--stdin"], index=index, input=data, binary=True)

    def remove_empty_parents(self, path):
        folder = os.path.dirname(path)
        while folder.startswith(self.root + os.sep):
            try:
                os.rmdir(folder)
            except OSError:
                return
            folder = os.path.dirname(folder)


def is_secret(path):
    name = path.rsplit("/", 1)[-1].lower()
    if name.startswith(".env") or name.endswith((".pem", ".key", ".p12", ".pfx")):
        return True
    if name in (".netrc", ".npmrc", ".pypirc"):
        return True
    if name.startswith("id_"):
        return "." not in name or name.endswith(".pub")
    return False


# ---------------------------------------------------------------- turn ledger

class Ledger:
    """turns.json in <git-common-dir>/serein/, locked for each change."""

    def __init__(self, repo):
        self.repo = repo
        folder = os.path.join(repo.common_dir(), "serein")
        os.makedirs(folder, exist_ok=True)
        self.path = os.path.join(folder, "turns.json")
        self.lock_path = self.path + ".lock"

    @contextlib.contextmanager
    def locked(self):
        with open(self.lock_path, "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                try:
                    with open(self.path) as f:
                        state = json.load(f)
                except (OSError, ValueError):
                    state = {}
                state.setdefault("turns", [])
                state.setdefault("seq", 0)
                yield state
                tmp = self.path + ".tmp"
                with open(tmp, "w") as f:
                    json.dump(state, f, indent=1)
                os.replace(tmp, self.path)
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)


def open_turn(state, session):
    for turn in reversed(state["turns"]):
        if turn.get("after") is None and turn.get("session") == session:
            return turn
    return None


def close(repo, turn, tree):
    turn["after"] = tree
    turn["ended"] = int(time.time())
    if turn["before"] == tree:
        repo.drop(turn["id"])
        turn["empty"] = True
    else:
        repo.keep(tree, turn["id"], "after")


def prune(repo, state):
    state["turns"] = [t for t in state["turns"] if not t.get("empty")]
    while len(state["turns"]) > KEEP_TURNS:
        repo.drop(state["turns"].pop(0)["id"])


def hook_begin(repo, event):
    session = str(event.get("session_id", ""))[:36]
    prompt = " ".join(str(event.get("prompt", "")).split())
    tree, skipped = repo.capture()
    with Ledger(repo).locked() as state:
        previous = open_turn(state, session)
        if previous:
            close(repo, previous, tree)  # the last turn was interrupted before Stop
        state["seq"] += 1
        turn = {
            "id": time.strftime("%Y%m%d-%H%M%S") + f"-{state['seq']:04d}",
            "session": session, "prompt": prompt[:120], "started": int(time.time()),
            "before": tree, "after": None, "skipped": skipped[:20],
        }
        if UNDO_PROMPT.match(prompt):
            turn["kind"] = "undo"
        repo.keep(tree, turn["id"], "before")
        state["turns"].append(turn)
        prune(repo, state)


def hook_end(repo, event):
    session = str(event.get("session_id", ""))[:36]
    tree, _ = repo.capture()
    with Ledger(repo).locked() as state:
        turn = open_turn(state, session)
        if turn:
            close(repo, turn, tree)
        prune(repo, state)


# ---------------------------------------------------------------- commands

def find_turn(state, ident):
    matches = [t for t in state["turns"] if t["id"] == ident or t["id"].endswith("-" + ident.zfill(4))]
    if not matches:
        raise Refused(f"No turn {ident}. Run `list` to see the saved turns.")
    return matches[-1]


def undoable(repo, state):
    for turn in reversed(state["turns"]):
        if turn.get("after") and not turn.get("empty") and turn.get("kind") != "undo" and not turn.get("undone"):
            if repo.changed(turn["before"], turn["after"]):
                return turn
    raise Refused("Nothing to undo: no finished turn changed files in this project.")


def cmd_list(repo, args):
    with Ledger(repo).locked() as state:
        turns = [t for t in state["turns"] if not t.get("empty")][-args.n:]
        if not turns:
            print("No saved turns yet. A turn is saved each time you send Claude a prompt in a git project.")
            return
        print(f"{'turn':<6} {'when':<16} {'files':>5}  prompt")
        for t in reversed(turns):
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(t["started"]))
            if t.get("after"):
                files = str(len(repo.changed(t["before"], t["after"])))
            else:
                files = "…"
            tag = " [undo]" if t.get("kind") == "undo" else " [undone]" if t.get("undone") else ""
            print(f"{t['id'][-4:]:<6} {when:<16} {files:>5}  {t['prompt'][:70]}{tag}")


def cmd_diff(repo, args):
    with Ledger(repo).locked() as state:
        turn = find_turn(state, args.turn) if args.turn else undoable(repo, state)
    if not turn.get("after"):
        raise Refused("That turn is still running.")
    print(f"Turn {turn['id'][-4:]}: {turn['prompt'][:100]}")
    print(repo.run(["diff", "--stat", "--no-color", turn["before"], turn["after"]]).stdout)
    if not args.stat:
        print(repo.run(["diff", "--no-color", "--no-ext-diff", turn["before"], turn["after"]]).stdout)


def cmd_undo(repo, args):
    with Ledger(repo).locked() as state:
        turn = find_turn(state, args.turn) if args.turn else undoable(repo, state)
        if not turn.get("after"):
            raise Refused("That turn is still running; it can be undone once it finishes.")
        paths = repo.changed(turn["before"], turn["after"])
        if not paths:
            raise Refused(f"Turn {turn['id'][-4:]} changed no files.")
        current, _ = repo.capture()
        edited = repo.changed(turn["after"], current, paths)
        print(f"Undo turn {turn['id'][-4:]}: {turn['prompt'][:100]}")
        for path in paths:
            print(f"  {'!' if path in edited else ' '} {path}")
        if edited and not args.force:
            raise Refused(f"{len(edited)} of these files (marked !) changed again after that turn. "
                          "Undo would overwrite those later changes. Run again with --force to undo anyway.")
        if args.dry_run:
            print("Dry run: nothing changed.")
            return
        repo.restore(turn["before"], paths)
        turn["undone"] = int(time.time())
        running = [t for t in state["turns"] if t.get("after") is None]
        if running:
            running[-1]["kind"] = "undo"  # the turn doing this undo is not itself a target for the next one
            running[-1]["undo_of"] = turn["id"]
        print(f"Restored {len(paths)} file(s) to how they were before that turn. "
              "Your commits, index and branches were not touched.")


def cmd_clear(repo, args):
    with Ledger(repo).locked() as state:
        for turn in state["turns"]:
            repo.drop(turn["id"])
        state["turns"] = []
    print("Deleted every saved turn for this repository.")


def main():
    parser = argparse.ArgumentParser(prog="turns.py", description="Per-turn snapshots and Undo.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("begin")
    sub.add_parser("end")
    p = sub.add_parser("list")
    p.add_argument("-n", type=int, default=15)
    p = sub.add_parser("diff")
    p.add_argument("turn", nargs="?")
    p.add_argument("--stat", action="store_true")
    p = sub.add_parser("undo")
    p.add_argument("turn", nargs="?")
    p.add_argument("--force", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    sub.add_parser("clear")
    args = parser.parse_args()

    hook = args.cmd in ("begin", "end")
    event = {}
    if hook:
        try:
            event = json.load(sys.stdin)
        except ValueError:
            event = {}
    folder = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()
    try:
        repo = Repo.find(folder)
        if repo is None:
            if not hook:
                print("Not a git repository: undo needs the project to be in git (run `git init`).")
                return 1
            return 0
        {"begin": hook_begin, "end": hook_end}.get(args.cmd, lambda r, e: None)(repo, event) if hook else \
            {"list": cmd_list, "diff": cmd_diff, "undo": cmd_undo, "clear": cmd_clear}[args.cmd](repo, args)
    except Refused as refusal:
        if hook:
            print(f"serein-lite: no snapshot this turn. {refusal}", file=sys.stderr)
            return 0
        print(refusal)
        return 1
    except Exception as error:  # a hook must never get in the way of the turn
        if hook:
            print(f"serein-lite: snapshot failed: {error}", file=sys.stderr)
            return 0
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
