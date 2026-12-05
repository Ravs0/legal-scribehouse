---
name: explain-visually
description: Explain a dense answer, research result, comparison or process with the simplest useful visual (a table, a Mermaid diagram, a small text chart or numbered steps). Use proactively when explaining what happened, how something works or what to do next. Default to one visual and at most one short sentence outside it. Keep simple answers as text.
license: MIT
---

# Explain visually

Make the answer easy to understand and useful to act on. Start from the person's actual question: decide what they need to understand or do next, then pick the one format that makes that easiest.

| The answer is… | Use |
| --- | --- |
| A fact or a simple next step | A short text answer. No visual. |
| Comparable options or quantities | A Markdown table with real values. |
| A trend or distribution | A small text bar chart (`█`) with the real numbers beside each bar. |
| Relationships, dependencies, a decision path | A Mermaid `flowchart` or `graph`. |
| Who talks to whom, in what order | A Mermaid `sequenceDiagram`. |
| A process or cause and effect | 3 to 5 numbered steps, one idea each. |

Choose the format yourself; don't wait to be asked for a chart. If the person asks for plain text or a particular format, use that.

## Shape of the reply

- One visual, with a plain one-line takeaway above it. Don't repeat the visual in prose afterwards.
- A clear title, a few labeled objects, one idea per row, node or step. Leave out decorative badges, counters and repeated headings.
- Explain the subject itself, not a recap of what you did ("data moves from memory to disk", not "I read two files").
- If the person wants to keep or share it, write it to a file (`.md`, or `.html` for something interactive) rather than only showing it in chat.

## Mermaid rules

- Keep it under about 12 nodes; split anything bigger.
- Quote labels that contain punctuation: `A["Write (cached)"]`.
- Label edges with the action or condition: `A -->|flush| B`.
- If the person's viewer may not render Mermaid, add a numbered-steps fallback below it.

## Keep the evidence honest

- Use only values you were given, read or calculated. Never invent counts, percentages or confidence scores to make a visual look complete.
- Keep each condition next to the claim it qualifies. A mechanism that depends on a setting must not become an unconditional promise in the title.
- Separate what happened, what the sources support and what is still uncertain. A page being read is not a claim being confirmed.
- Put one short, specific caveat inside the visual (a final row, node or step) when it changes the takeaway or the next step.

A visual grants no new permission: it doesn't let you read more data, publish, send or carry out what it depicts.
