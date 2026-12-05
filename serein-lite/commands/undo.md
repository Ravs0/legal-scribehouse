---
description: Undo the file changes from Claude's last turn (or a given turn), restored from a private git snapshot.
argument-hint: "[turn] [--force] [--dry-run]"
allowed-tools: Bash(python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/turns.py:*)
---

Run this command exactly once, with Bash:

```
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/turns.py" undo $ARGUMENTS
```

Then report the result in one or two lines: which turn was undone and how many files were restored.

- If it refuses because files changed again after that turn, show the listed files and ask whether to run it again with `--force`. Don't add `--force` yourself.
- If it says there is nothing to undo, or the project isn't a git repository, say so.
- Don't try to undo the changes any other way (no `git checkout`, `git reset`, or re-editing files by hand).
