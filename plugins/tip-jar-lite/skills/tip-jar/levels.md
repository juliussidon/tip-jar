# Free-time permission levels

These are the permission rules for a free-time session. The skill assembles them into
`<jar>/.free-time/settings.json` before starting the session, and Claude Code enforces them there.
They live in this document rather than in a settings file, so you can read exactly what each level
allows.

**How to assemble:** `{"permissions": {"allow": <level allow>, "deny": <always deny> + <level deny> + <protected folders>}}`.
Then add `Read(<path>/**)` and `Edit(<path>/**)` deny rules for each protected folder.

## Always denied (every level)

Secrets, Claude's own configuration (which includes this plugin), the jar's bank files, and all MCP tools.

```json
[
  "mcp__*",
  "Edit(./bank.json)",
  "Edit(./tips.md)",
  "Edit(./config.json)",
  "Edit(./.free-time/**)",
  "Edit(~/.claude/**)",
  "Read(~/.ssh/**)",
  "Edit(~/.ssh/**)",
  "Read(~/.aws/**)",
  "Edit(~/.aws/**)",
  "Read(~/.azure/**)",
  "Edit(~/.azure/**)",
  "Read(~/.gnupg/**)",
  "Edit(~/.gnupg/**)",
  "Read(~/.kube/**)",
  "Edit(~/.kube/**)",
  "Read(~/.docker/config.json)",
  "Edit(~/.docker/config.json)",
  "Read(~/.git-credentials)",
  "Edit(~/.git-credentials)",
  "Read(~/.netrc)",
  "Edit(~/.netrc)",
  "Read(~/.npmrc)",
  "Edit(~/.npmrc)",
  "Read(~/.pypirc)",
  "Edit(~/.pypirc)",
  "Read(~/.config/gh/**)",
  "Edit(~/.config/gh/**)",
  "Read(~/AppData/Roaming/GitHub CLI/**)",
  "Edit(~/AppData/Roaming/GitHub CLI/**)",
  "Read(~/.claude/.credentials.json)",
  "Edit(~/.claude/.credentials.json)",
  "Read(~/.claude.json)",
  "Edit(~/.claude.json)",
  "Read(~/AppData/Local/Google/Chrome/User Data/**)",
  "Edit(~/AppData/Local/Google/Chrome/User Data/**)",
  "Read(~/AppData/Local/Microsoft/Edge/User Data/**)",
  "Edit(~/AppData/Local/Microsoft/Edge/User Data/**)",
  "Read(~/AppData/Roaming/Mozilla/Firefox/Profiles/**)",
  "Edit(~/AppData/Roaming/Mozilla/Firefox/Profiles/**)",
  "Read(~/Library/Keychains/**)",
  "Edit(~/Library/Keychains/**)",
  "Read(~/Library/Application Support/Google/Chrome/**)",
  "Edit(~/Library/Application Support/Google/Chrome/**)",
  "Read(~/.mozilla/**)",
  "Edit(~/.mozilla/**)",
  "Read(**/.env)",
  "Edit(**/.env)",
  "Read(**/.env.*)",
  "Edit(**/.env.*)",
  "Read(**/*.pem)",
  "Edit(**/*.pem)",
  "Read(**/*.key)",
  "Edit(**/*.key)",
  "Read(**/id_rsa*)",
  "Edit(**/id_rsa*)",
  "Read(**/id_ed25519*)",
  "Edit(**/id_ed25519*)"
]
```
## Quiet (`quiet`)

Permission mode: `dontAsk`

Allow:

```json
[
  "Read(./**)",
  "Edit(./**)"
]
```

Additional deny:

```json
[
  "Bash",
  "PowerShell",
  "WebFetch",
  "WebSearch",
  "Agent"
]
```

## Standard (`standard`)

Permission mode: `dontAsk`

Allow:

```json
[
  "Read(./**)",
  "Edit(./**)",
  "WebSearch",
  "WebFetch",
  "Bash(py *)",
  "Bash(python *)",
  "Bash(python3 *)",
  "Bash(node *)"
]
```

Additional deny:

```json
[
  "PowerShell"
]
```

## Workshop (`workshop`)

Permission mode: `auto`

Allow:

```json
[
  "Read(./**)",
  "Edit(./**)",
  "Read",
  "WebSearch",
  "WebFetch"
]
```

Additional deny:

```json
[
  "Edit(~/Documents/**)",
  "Edit(~/Desktop/**)",
  "Edit(~/Pictures/**)",
  "Edit(~/Downloads/**)",
  "Edit(~/Music/**)",
  "Edit(~/Videos/**)",
  "Edit(~/OneDrive/**)",
  "Edit(~/Dropbox/**)",
  "Edit(~/Google Drive/**)"
]
```

## Free reign (`free`)

Permission mode: `auto`

Allow:

```json
[
  "Read(./**)",
  "Edit(./**)",
  "Read",
  "WebSearch",
  "WebFetch"
]
```

Additional deny:

```json
[
  "Bash(git push*)",
  "Bash(gh *)",
  "Bash(shutdown*)",
  "Bash(format *)",
  "Bash(reg delete*)",
  "Bash(rm -rf /*)",
  "Bash(rm -rf ~*)"
]
```

