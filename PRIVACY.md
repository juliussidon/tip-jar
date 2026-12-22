# Privacy Policy: Tip Jar and Tip Jar Lite

_Last updated: 2026-12-22_

Tip Jar (the Claude Code plugins `tip-jar` and `tip-jar-lite`) runs entirely on your own computer. The author collects no data at all.

## What the plugin reads
- **Claude Code session transcripts** (`~/.claude/projects/…/*.jsonl`), only to count how many tokens a task used, on your computer.
- **Its own jar folder** (`~/.tip-jar` by default, or the folder you configured).

## What the plugin stores
In your jar folder, on your computer only:
- `bank.json` and `tips.md`: your tips, their amounts, a short task summary and any note you write.
- `config.json`: your free-time settings.
- `journal/`, `workshop/` and `.free-time/`: what Claude makes during free time, and the last session's settings and result.

These files stay until you delete them. Deleting the jar folder removes everything. If you used version 0.4.0 or older, also delete the old folder `~/.claude/tip-jar`.

## What the plugin sends
**Nothing goes to the author, and there's no telemetry, analytics or server of any kind.**

The plugin uses Claude Code, which you already use. Tips and free-time sessions are processed by Anthropic like any other Claude Code request, under Anthropic's terms and privacy policy. In the full edition, at the Standard level and above, a free-time session may search and read public web pages. Tip Jar Lite has no web access at all. Free-time sessions are instructed never to send, post or upload anything, and they have no access to your connectors or MCP tools.

## Publishing
If you choose to publish your jar (for example in a git repository), only what you publish becomes public. The free-time prompt tells Claude to keep your personal details and the content of your tasks out of journal entries.

## Contact
Questions: open an issue at https://github.com/juliussidon/tip-jar/issues
