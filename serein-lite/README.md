# serein-lite

A Claude Code plugin with the parts of the [Serein](https://github.com/codejunkie99/Serein-Bot) Mac assistant that make sense inside Claude Code. It runs anywhere Claude Code does: your terminal, the desktop app, or a cloud session.

| Feature | What it does |
| --- | --- |
| **Undo any turn** | Before and after each prompt, the project's files are saved as a private git snapshot. `/serein-lite:undo` puts back what Claude's last turn changed. |
| **Asks first** | Three levels for when Claude must ask before acting: `every`, `risky` (default) or `allow`. Risky commands always ask. |
| **explain-visually** skill | Answers dense questions with one table, Mermaid diagram or set of steps, and keeps caveats honest. |
| **ui-sdk** skill | Builds web interfaces with [ui-sdk](https://ui-sdk.dev) so every control has keyboard support and a name an agent can use. |

## Install

In Claude Code:

```
/plugin marketplace add <owner>/serein-lite
/plugin install serein-lite@serein-lite
```

From a local checkout, use `/plugin marketplace add ./serein-lite` instead. Needs `python3` (3.8 or later) and `git`; nothing else is installed.

## Commands

| Command | |
| --- | --- |
| `/serein-lite:undo` | Undo the latest turn that changed files. Run it again to step further back. |
| `/serein-lite:undo 0007 --dry-run` | Show what undoing turn 0007 would restore, without changing anything. |
| `/serein-lite:turns` | List recent turns and how many files each changed. |
| `/serein-lite:turns 0007` | Summarize what turn 0007 changed. |
| `/serein-lite:asks` | Show the current level. |
| `/serein-lite:asks allow` | Set the level for this project (`--everywhere` for all projects). |

## How Undo works

- On each prompt (`UserPromptSubmit`) and when Claude finishes (`Stop`), `scripts/turns.py` writes the working tree into git through a **temporary index** and keeps the tree under `refs/serein/turns/<turn>/before` and `.../after`.
- Your index, branches, stash, commits and config are never changed, and nothing is pushed. The refs are local; `git push` doesn't send them unless you push `refs/serein/*` explicitly.
- Undo restores only the files that turn changed. If you edited one of them afterwards, it refuses and lists them; `--force` overwrites.
- Untracked files that look like secrets (`.env*`, `*.pem`, `*.key`, SSH keys, `.npmrc` …) or are over 5 MB are never written into git, and Undo never touches them. Ignored files are left out too.
- Turns that changed nothing are discarded; the last 100 are kept. Remove them all with `python3 scripts/turns.py clear`.
- The repository is treated as untrusted: git runs with no hooks, no fsmonitor, no system config, and every filter driver the repository defines switched off.
- Only works in a git repository. Outside one, the hooks do nothing.

## Asks first levels

| Level | What happens |
| --- | --- |
| `every` | Ask before every shell command, file edit, web fetch and MCP tool. |
| `risky` | Ask before risky steps only; everything else follows your normal Claude Code permissions. **Default.** |
| `allow` | Ordinary steps run without asking. Risky steps still ask. |

**Risky** means a shell command that deletes, uses `sudo`, changes the system, runs inline or downloaded code (`| bash`, `python -c`, `$(...)`), overwrites a file with `>`, force-pushes or resets, pushes or publishes (`git push`, `npm publish`, `gh pr create`), sends data with `curl -X POST`/`-d`/`-F`, or names a payment service. It also covers an edit to a likely secret or a file outside the project, and an MCP tool whose name sends, posts, deletes, shares or pays. The word lists come from Serein's `LocalExecution.swift`.

The level is stored in `~/.claude/serein.json`, per project. A repository's own `.claude/serein.json` can make the level stricter but never looser, so a cloned project can't turn the prompts off. Changing the level always asks you first. `SEREIN_ASKS=every|risky|allow` overrides it for one session.

This is a convenience layer on top of Claude Code's permission system, not a sandbox: word matching can be worked around by a determined command.

## What was left out

Serein is a ~270k-line macOS app. Everything tied to the Mac or to Serein's own UI was pruned: the other AI app drivers (Codex, Cursor, Gemini, Grok, OpenCode, Pi, Ollama, LM Studio), the ⌘E window, dictation, auto-update, the built-in browser, Mac app control, Serein-hosted computers, teams, the hologram avatar, Keychain fills and the Serein plugin marketplace. The `design-your-look` and `connect-computer` skills depend on Serein-only tools and were dropped.

## Tests

```
python3 -m unittest discover -s tests
```

## License

MIT. Based on Serein by the Serein contributors; see [LICENSE](LICENSE).
