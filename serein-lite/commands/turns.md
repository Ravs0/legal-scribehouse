---
description: List the saved turns Undo can restore, or show what one turn changed.
argument-hint: "[turn]"
allowed-tools: Bash(python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/turns.py:*)
---

If `$ARGUMENTS` is empty, run with Bash:

```
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/turns.py" list
```

and show its table as is.

If `$ARGUMENTS` names a turn, run:

```
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/turns.py" diff $ARGUMENTS --stat
```

and summarize what that turn changed. Mention that `/serein-lite:undo <turn>` restores it.
