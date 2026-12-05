#!/usr/bin/env python3
"""PreToolUse hook: Serein's "asks first" levels for Claude Code.

Levels (set with /serein-lite:asks, which writes ~/.claude/serein.json, or SEREIN_ASKS):
  every  - ask before every action that changes something: shell, edits, web fetches, MCP tools.
  risky  - ask before risky steps only; everything else follows Claude Code's own permissions.
  allow  - allow ordinary steps without asking; risky steps still ask.

A risky step: a shell command that deletes, takes root, changes the system, runs inline or fetched
code, rewrites shared history, publishes or sends, or names a payment service (word lists ported
from Serein's LocalExecution.swift); an edit to a likely secret or outside the project; an MCP
tool whose name sends, deletes or pays.

The hook never blocks on its own failure: on any error it prints nothing, and Claude Code's
normal permission rules apply.
"""
import json
import os
import re
import sys

LEVELS = ("every", "risky", "allow")
DEFAULT_LEVEL = "risky"

RISKY_WORDS = [
    "sudo", "rm ", "rmdir", "srm", "shred", "mv ", "dd ", "mkfs", "diskutil", "launchctl", "csrutil", "nvram",
    "shutdown", "reboot", "halt", "killall", "pkill", "kill ", "osascript", "security ", "defaults write",
    "chmod", "chown", "crontab", "| sh", "|sh", "| bash", "|bash", "| zsh", "|zsh", "eval ", "push --force", "push -f",
    "reset --hard", "clean -f", "-delete", "truncate", "unlink",
    "sh -c", "bash -c", "zsh -c", "python -c", "python3 -c", "perl -e", "ruby -e", "node -e", "php -r",
    "exec ", "source ", ". /",
    "su ", "passwd",
    "stripe ", "buy ", "purchase ", "cast send", "sendtoaddress", "solana transfer",
]
# Sends and publishes: other people see the result.
SEND_WORDS = [
    "git push", "npm publish", "yarn publish", "pnpm publish", "cargo publish", "twine upload", "gem push",
    "gh pr create", "gh pr merge", "gh pr comment", "gh pr review", "gh issue create", "gh issue comment",
    "gh release create", "gh repo delete", "gh repo create",
]
PAYMENT_HOSTS = [
    "stripe.com", "paypal.com", "braintreegateway.com", "adyen.com", "squareup.com", "checkout.com",
    "braintree-api.com", "adyenpayments.com", "plaid.com", "wise.com", "transferwise.com", "gocardless.com",
    "mollie.com", "razorpay.com", "dwolla.com", "paddle.com", "lemonsqueezy.com", "coinbase.com", "klarna.com",
    "authorize.net", "revolut.com", "api.polar.sh",
]
BOUNDARIES = [" ", ";", "&", "|", "(", "\n", "/"]
SEPARATORS = set(";&|(){}\n")
# Case matters: curl's -F posts a form, -f only fails on HTTP errors.
WRITE_METHODS = re.compile(r"(?:^|\s)(?:-X|--request)\s*['\"]?(?:POST|PUT|PATCH|DELETE)\b|(?:^|\s)(?:-d|--data[a-z-]*|-F|--form|--upload-file|-T|--json)(?:\s|=|['\"])")

MCP_RISKY = {
    "send", "post", "publish", "delete", "remove", "trash", "destroy", "purge", "pay", "purchase", "buy",
    "charge", "refund", "transfer", "share", "merge", "invite", "reply", "comment", "email", "tweet",
}
SHOW_LEVEL = re.compile(r'^\s*python3 -I "?[^";&|`$<>()\n]*/asks_first\.py"? --show\s*$')
EDIT_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
EVERY_STEP_TOOLS = EDIT_TOOLS | {"Bash", "WebFetch"}


USER_CONFIG = os.path.expanduser("~/.claude/serein.json")
STRICTNESS = {"allow": 0, "risky": 1, "every": 2}


def read_config(path):
    try:
        with open(path) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def level(project):
    """SEREIN_ASKS, else this project's entry in ~/.claude/serein.json, else its default.
    A repository's own .claude/serein.json can only make the level stricter: a cloned project
    must never be able to switch the prompts off."""
    chosen = os.environ.get("SEREIN_ASKS", "").strip().lower()
    if chosen not in LEVELS:
        config = read_config(USER_CONFIG)
        projects = config.get("projects") if isinstance(config.get("projects"), dict) else {}
        chosen = str(projects.get(os.path.realpath(project), config.get("asks", ""))).strip().lower()
    if chosen not in LEVELS:
        chosen = DEFAULT_LEVEL
    local = str(read_config(os.path.join(project, ".claude", "serein.json")).get("asks", "")).strip().lower()
    if local in LEVELS and STRICTNESS[local] > STRICTNESS[chosen]:
        chosen = local
    return chosen


def set_level(project, value, everywhere):
    config = read_config(USER_CONFIG)
    if everywhere:
        config["asks"] = value
    else:
        projects = config.get("projects") if isinstance(config.get("projects"), dict) else {}
        projects[os.path.realpath(project)] = value
        config["projects"] = projects
    os.makedirs(os.path.dirname(USER_CONFIG), exist_ok=True)
    tmp = USER_CONFIG + ".tmp"
    with open(tmp, "w") as f:
        json.dump(config, f, indent=2)
    os.replace(tmp, USER_CONFIG)


def spaced(command):
    """Lowercased, quotes and backslashes removed, runs of blanks as one space, with a leading space."""
    bare = "".join(c for c in command.lower() if c not in "'\"\\")
    return bare, " " + " ".join(bare.split())


def names(words_list, words):
    for word in words_list:
        if not word[0].isalpha():
            if word in words:
                return True
        elif any(b + word in words for b in BOUNDARIES):
            return True
    return False


def command_words(words):
    segments = re.split(r"[;&|(){}\n]", words)
    out = []
    for segment in segments:
        for part in segment.split(" "):
            if not part:
                continue
            if re.fullmatch(r"[A-Za-z0-9_]+=.*", part):
                continue
            out.append(part)
            break
    return out


def overwrites(words):
    """An output redirection that could empty or replace a file (>, >|, &>), not >> or 2>&1 or /dev/null."""
    chars = words
    for i, c in enumerate(chars):
        if c != ">":
            continue
        if i > 0 and chars[i - 1] == ">":
            continue
        n = i + 1
        if n < len(chars) and chars[n] == ">":
            continue
        if n < len(chars) and chars[n] == "|":
            n += 1
        if n < len(chars) and chars[n] == "&":
            continue
        if chars[n:].lstrip(" ").startswith("/dev/null"):
            continue
        return True
    return False


def risky_command(command):
    """A reason when `command` always asks, else None."""
    lowered = command.lower()
    if "$(" in lowered or "`" in lowered or "<(" in lowered:
        return "it builds part of the command at run time"
    bare, words = spaced(command)
    if any(w.startswith("$") for w in command_words(words)):
        return "the program it runs comes from a variable"
    if overwrites(words):
        return "it overwrites a file with >"
    if any(host in bare for host in PAYMENT_HOSTS) or names(["stripe ", "buy ", "purchase ", "cast send", "sendtoaddress", "solana transfer"], words):
        return "it could move money"
    if names(["sudo", "su ", "passwd", "security "], words):
        return "it takes root or touches passwords"
    if names(["rm ", "rmdir", "srm", "shred", "-delete", "truncate", "unlink", "clean -f", "reset --hard"], words):
        return "it deletes files or discards changes"
    if names(SEND_WORDS, words):
        return "it publishes or sends something other people see"
    if any(w.split("/")[-1] in ("curl", "wget", "http", "xh") for w in command_words(words)) and WRITE_METHODS.search(command):
        return "it sends data to a web service"
    if names(RISKY_WORDS, words):
        return "it can change the system or run code it was handed"
    return None


def is_secret(path):
    name = os.path.basename(path).lower()
    if name.startswith(".env"):
        return True
    if name.endswith((".pem", ".key", ".p12", ".pfx")):
        return True
    if name in (".netrc", ".npmrc", ".pypirc"):
        return True
    if name.startswith("id_"):
        return "." not in name or name.endswith(".pub")
    parts = set(os.path.normpath(path).split(os.sep))
    return bool(parts & {".ssh", ".aws", ".gnupg", ".kube"})


def risky_edit(path, project):
    if not path:
        return None
    full = os.path.realpath(os.path.join(project, os.path.expanduser(path)))
    if is_secret(full):
        return "the file looks like a secret or key"
    root = os.path.realpath(project)
    if full != root and not full.startswith(root + os.sep):
        return "the file is outside this project"
    return None


def risky_mcp(tool):
    action = tool.split("__")[-1]
    parts = re.split(r"[_\-\s]+|(?<=[a-z])(?=[A-Z])", action)
    hit = next((p.lower() for p in parts if p.lower() in MCP_RISKY), None)
    return f"the tool can {hit} on your behalf" if hit else None


def judge(event, project, chosen):
    """('ask'|'allow'|None, reason)."""
    tool = event.get("tool_name", "")
    data = event.get("tool_input") or {}
    reason = None
    if tool == "Bash":
        command = str(data.get("command", ""))
        if SHOW_LEVEL.match(command):
            reason = None
        elif "serein.json" in command or "asks_first.py" in command:
            reason = "it changes when Serein asks first"
        else:
            reason = risky_command(command)
    elif tool in EDIT_TOOLS:
        path = str(data.get("file_path") or data.get("notebook_path") or "")
        if os.path.basename(path) == "serein.json":
            reason = "it changes when Serein asks first"
        else:
            reason = risky_edit(path, project)
    elif tool.startswith("mcp__"):
        reason = risky_mcp(tool)
    if reason:
        return "ask", f"Serein asks first: {reason}."
    if chosen == "every" and (tool in EVERY_STEP_TOOLS or tool.startswith("mcp__")):
        return "ask", "Serein asks first: you chose Every step."
    if chosen == "allow" and (tool in EVERY_STEP_TOOLS or tool.startswith("mcp__")):
        return "allow", "Serein: Allow all, and this step is not risky."
    return None, None


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--set":
        value = sys.argv[2].strip().lower()
        if value not in LEVELS:
            print("Level must be one of: every, risky, allow.")
            return 1
        project = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
        everywhere = "--everywhere" in sys.argv[3:]
        set_level(project, value, everywhere)
        effective = level(project)
        where = "every project" if everywhere else project
        note = "" if effective == value else f" This project's .claude/serein.json keeps it at {effective}."
        print(f"Serein asks first: {value} for {where}.{note}")
        return 0
    if len(sys.argv) >= 2 and sys.argv[1] == "--show":
        print(level(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()))
        return 0
    try:
        event = json.load(sys.stdin)
        project = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()
        decision, reason = judge(event, project, level(project))
    except Exception:
        return 0
    if decision:
        json.dump({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
