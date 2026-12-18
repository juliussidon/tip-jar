# Security Policy

## Reporting a vulnerability

Please **don't** open a public issue for security problems.

Report them privately through GitHub's private vulnerability reporting:
**https://github.com/juliussidon/tip-jar/security/advisories/new**

Please include:
- which edition and version (`tip-jar` or `tip-jar-lite`, as listed in `plugin.json`)
- what can happen, and how to reproduce it
- for free-time issues: the level (Quiet, Standard, Workshop, Free reign) and, if possible, the relevant part of `.free-time/settings.json`

You'll get a first answer within 7 days. Confirmed issues are fixed as quickly as possible and credited in the release notes, unless you prefer not to be named.

## In scope

- A free-time session getting around its permission rules, for example reading secrets, editing protected folders, Claude's configuration or the jar's bank files, or using MCP tools.
- The plugin reading or sending data beyond what [PRIVACY.md](PRIVACY.md) and the README describe.
- Anything that lets a third party (a web page, a file, a journal entry) take control of a free-time session.

## Supported versions

Only the latest release of each edition gets fixes.
