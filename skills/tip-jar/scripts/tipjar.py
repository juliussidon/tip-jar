#!/usr/bin/env python3
"""Tip Jar helper: count task tokens, keep the bank, run free time.

Subcommands (all print JSON to stdout):
  count      [--session ID] [--transcript PATH] [--list K] [--pick 1,3]
  deposit    AMOUNT --task-tokens N --percent P [--summary S] [--note N]
  balance
  config     [--level L [--i-understand]] [--min-balance N] [--max-usd F|none] [--protect P ...] [--model M|none]
  free-time  [--budget N] [--force] [--preview] [--confirm-free-reign]

Data lives in the folder given with --jar (before the subcommand), or in
~/.tip-jar. Nothing else configures where it lives.
Only the Python standard library is used.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PERCENTS = (5, 10, 15)
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")


# ---------------------------------------------------------------- paths

JAR_OVERRIDE = None  # set from --jar
NOTICE = None  # something the user should hear once, added to the output


def claude_home():
    return os.path.join(HOME, ".claude")


def jar_home():
    """The jar folder, created if needed.

    Up to version 0.4.0 the default was ~/.claude/tip-jar. Claude Code never lets a
    session write inside a .claude folder, so free time could not save anything there.
    That old default now means ~/.tip-jar, and an existing old jar is copied over once.
    """
    old = os.path.normpath(os.path.join(claude_home(), "tip-jar"))
    home = os.path.normpath(os.path.expanduser(JAR_OVERRIDE or old))
    if home == old:
        home = os.path.join(HOME, ".tip-jar")
        adopt_old_jar(old, home)
    for sub in ("journal", "workshop", ".free-time"):
        os.makedirs(os.path.join(home, sub), exist_ok=True)
    return home


copy_file = shutil.copy2


def is_link(path):
    return os.path.islink(path) or getattr(os.path, "isjunction", lambda p: False)(path)


def files_in(folder):
    """Relative paths of all files in a folder. Links are skipped: they may lead anywhere."""
    found = []
    for base, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not is_link(os.path.join(base, d))]
        found += [os.path.relpath(os.path.join(base, f), folder)
                  for f in files if not is_link(os.path.join(base, f))]
    return found


def remove_if_empty(folder):
    """Remove a folder that holds nothing but empty folders. Returns False if it holds more."""
    try:
        for base, _, _ in os.walk(folder, topdown=False):
            os.rmdir(base)  # refuses to remove anything that is not empty
        return True
    except OSError:
        return False


def adopt_old_jar(old, new):
    """Copy the jar from the old default place, once. The old folder is only ever added to:
    a note in it says the move is done, so a jar the user deletes later doesn't come back."""
    global NOTICE
    note = os.path.join(old, "MOVED.txt")
    if os.path.exists(note) or not files_in(old):
        return
    if os.path.exists(new) and not remove_if_empty(new):
        NOTICE = ("An older jar in %s was not copied, because %s is already in use. "
                  "The older one is still there." % (old, new))
    else:
        skipped = copy_jar(old, new)
        NOTICE = "The jar now lives in %s. It was copied from %s, which is still there." % (new, old)
        if skipped:
            NOTICE += " These workshop files could not be copied: " + ", ".join(skipped)
    try:
        with open(note, "w", encoding="utf-8") as fh:
            fh.write(NOTICE + "\nTip Jar no longer uses this folder.\n")
    except OSError:
        pass  # worst case: the same notice appears again


def copy_jar(old, new):
    """Copy into a temporary folder and rename it at the end, so an interrupted copy never
    looks like a finished jar. Returns the workshop files that could not be copied."""
    tmp = tempfile.mkdtemp(prefix=".tip-jar-copy-", dir=HOME)
    skipped = []
    try:
        for name in files_in(old):
            target = os.path.join(tmp, name)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            try:
                copy_file(os.path.join(old, name), target)
            except OSError:
                if name.split(os.sep)[0] not in ("workshop", ".free-time"):
                    raise  # bank, settings and journal must be complete
                skipped.append(name)
        os.rename(tmp, new)
    except OSError as e:
        shutil.rmtree(tmp, ignore_errors=True)
        if os.path.exists(os.path.join(new, "bank.json")):
            return []  # another Tip Jar command finished the same copy first
        fail("The jar in %s could not be copied to %s. Nothing was changed there. "
             "Fix the cause and try again, or choose another Jar folder." % (old, new), reason=str(e))
    return skipped


def jar_file(name):
    return os.path.join(jar_home(), name)


def find_transcript(session=None, transcript=None):
    if transcript:
        return transcript
    projects = os.path.join(claude_home(), "projects")
    if session and re.fullmatch(r"[0-9A-Za-z-]+", session):
        hits = glob.glob(os.path.join(projects, "*", session + ".jsonl"))
        if hits:
            return hits[0]
    # Claude Code names the project folder after the cwd, with every
    # non-alphanumeric character replaced by "-".
    folder = os.path.join(projects, re.sub(r"[^A-Za-z0-9]", "-", os.getcwd()))
    candidates = glob.glob(os.path.join(folder, "*.jsonl"))
    if not candidates:
        candidates = glob.glob(os.path.join(projects, "*", "*.jsonl"))
    if not candidates:
        fail("no Claude Code transcript found under " + projects)
    return max(candidates, key=os.path.getmtime)


def fail(msg, **extra):
    extra["error"] = msg
    print(json.dumps(extra, indent=2, ensure_ascii=False))
    sys.exit(1)


def out(obj):
    if NOTICE:
        obj["notice"] = NOTICE
    print(json.dumps(obj, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------- counting

def prompt_text(content):
    """Return the human text of a user message, or None for tool results."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            return None
        parts = [b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"]
        return "\n".join(parts) if parts else None
    return None


def local_time(stamp):
    try:
        t = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        return t.astimezone().replace(microsecond=0).isoformat()
    except Exception:
        return stamp


def clean_preview(text, limit=160):
    text = re.sub(r"<command-message>.*?</command-message>", " ", text, flags=re.S)
    text = re.sub(r"<command-name>/?([^<]*)</command-name>", r"/\1 ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit] + ("..." if len(text) > limit else "")


def read_groups(path):
    """Split the transcript into prompt groups, each with its deduplicated usage."""
    groups, by_key = [], {}
    current, fallback_n = None, 0

    def group_for(key):
        if key not in by_key:
            g = {"key": key, "preview": "", "usage": {}, "started": None}
            by_key[key] = g
            groups.append(g)
        return by_key[key]

    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            kind = e.get("type")
            msg = e.get("message") or {}
            if kind == "user":
                text = prompt_text(msg.get("content"))
                pid = e.get("promptId")
                if pid:
                    current = group_for(pid)
                elif text is not None and not e.get("isMeta"):
                    fallback_n += 1
                    current = group_for("prompt-%d" % fallback_n)
                if current is not None and text and not e.get("isMeta") and not current["preview"]:
                    if not text.lstrip().startswith("<local-command"):
                        current["preview"] = clean_preview(text)
                        current["started"] = e.get("timestamp")
            elif kind == "assistant" and current is not None:
                usage = msg.get("usage")
                if not isinstance(usage, dict):
                    continue
                mid = msg.get("id") or e.get("uuid")
                seen = current["usage"].setdefault(mid, {})
                for field in ("input_tokens", "cache_creation_input_tokens",
                              "cache_read_input_tokens", "output_tokens"):
                    val = usage.get(field) or 0
                    if isinstance(val, int) and val > seen.get(field, 0):
                        seen[field] = val
    return groups


def usage_tokens(u):
    """Counted tokens: input + cache writes + output. Cache reads are left out."""
    return (u.get("input_tokens", 0) or 0) + (u.get("cache_creation_input_tokens", 0) or 0) \
        + (u.get("output_tokens", 0) or 0)


def session_tokens(session_id):
    """Tokens used by one session according to its own transcript, or None if there is none."""
    hits = glob.glob(os.path.join(claude_home(), "projects", "*", session_id + ".jsonl"))
    if not hits:
        return None
    return sum(usage_tokens(u) for g in read_groups(hits[0]) for u in g["usage"].values())


def summarize(group, index):
    t = {"input": 0, "cache_creation": 0, "cache_read": 0, "output": 0}
    for u in group["usage"].values():
        t["input"] += u.get("input_tokens", 0)
        t["cache_creation"] += u.get("cache_creation_input_tokens", 0)
        t["cache_read"] += u.get("cache_read_input_tokens", 0)
        t["output"] += u.get("output_tokens", 0)
    return {
        "index": index,
        "prompt": group["preview"],
        "started": local_time(group["started"]) if group["started"] else None,
        "api_calls": len(group["usage"]),
        "tokens": t["input"] + t["cache_creation"] + t["output"],
        "breakdown": t,
    }


def cmd_count(a):
    path = find_transcript(a.session, a.transcript)
    groups = read_groups(path)
    # The newest group is the /tip-jar call itself. Earlier groups without
    # token usage (local commands like /cost or /plan) are skipped.
    tasks = [g for g in groups[:-1] if g["usage"]]
    tasks = [summarize(g, i) for i, g in enumerate(reversed(tasks), 1)]  # 1 = most recent
    if not tasks:
        out({"transcript": path, "tokens": 0, "note": "no earlier task with token usage in this session"})
        return
    if a.list:
        out({"transcript": path, "tasks": tasks[:a.list]})
        return
    wanted = [1]
    if a.pick:
        wanted = sorted({int(x) for x in re.findall(r"\d+", a.pick)})
    picked = [t for t in tasks if t["index"] in wanted]
    if not picked:
        fail("no task with that index", available=len(tasks))
    total = sum(p["tokens"] for p in picked)
    out({
        "transcript": path,
        "prompts": picked,
        "tokens": total,
        "cache_read_not_counted": sum(p["breakdown"]["cache_read"] for p in picked),
        "tips": {str(p): round(total * p / 100) for p in PERCENTS},
        "earlier_tasks_available": len(tasks) - 1,
    })


# ---------------------------------------------------------------- bank + config

DEFAULT_CONFIG = {
    "level": "standard",
    "min_balance": 20000,
    "max_usd": None,
    "model": None,
    "protect": [],
    "timeout_minutes": 30,
}


def load_json(path, default, **extra):
    """Read a JSON object, filling gaps from default. extra is added to the error message.

    Only a missing file means "start fresh". A file that exists but can't be
    read stops the script: carrying on would overwrite it with an empty one.
    """
    data = {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
    except FileNotFoundError:
        pass
    except (OSError, ValueError) as e:
        fail("%s can't be read and was left as it is. Repair the file, or rename it to start fresh."
             % os.path.basename(path), path=path, reason=str(e), **extra)
    merged = json.loads(json.dumps(default))  # a real copy, so the default stays untouched
    merged.update(data)
    return merged


def save_json(path, data, **extra):
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
        os.replace(tmp, path)
    except OSError as e:
        fail("%s can't be saved. Is it open in another program?" % os.path.basename(path),
             path=path, reason=str(e), **extra)


def load_bank(**extra):
    return load_json(jar_file("bank.json"),
                     {"balance": 0, "total_tipped": 0, "total_spent": 0, "tips": [], "free_time": []}, **extra)


def load_config():
    cfg = load_json(jar_file("config.json"), DEFAULT_CONFIG)
    cfg["level"] = LEVEL_ALIASES.get(cfg["level"], cfg["level"])  # names used by older versions
    return cfg


def parse_max_usd(text):
    """'none' or 0 means no ceiling (None). Anything that isn't a sensible amount is refused."""
    if text.strip().lower() in ("none", ""):
        return None
    try:
        amount = float(text)
    except ValueError:
        amount = -1
    if not 0 <= amount < float("inf"):  # also false for nan
        fail("--max-usd must be a positive amount or 'none', not '%s'" % text)
    return amount or None


def now():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def append_log(line):
    path = jar_file("tips.md")
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8") as fh:
        if new:
            fh.write("# Tip log\n\n| When | Event | Tokens | Details |\n|---|---|---|---|\n")
        fh.write(line + "\n")


def md_cell(text):
    return (text or "").replace("|", "/").replace("\n", " ").strip()


def cmd_deposit(a):
    if a.amount <= 0:
        fail("amount must be positive")
    cfg, bank = load_config(), load_bank()  # read everything first, so a tip is banked fully or not at all
    tip = {"when": now(), "amount": a.amount, "task_tokens": a.task_tokens,
           "percent": a.percent, "summary": a.summary, "note": a.note}
    bank["tips"].append(tip)
    bank["balance"] += a.amount
    bank["total_tipped"] += a.amount
    save_json(jar_file("bank.json"), bank)
    if a.percent is not None and a.task_tokens:
        details = "%g%% of %s tokens" % (a.percent, "{:,}".format(a.task_tokens))
    else:
        details = "custom tip"
    if a.summary:
        details += ": " + md_cell(a.summary)
    if a.note:
        details += ' - "%s"' % md_cell(a.note)
    append_log("| %s | tip | +%s | %s |" % (tip["when"], "{:,}".format(a.amount), details))
    out({"ok": True, "deposited": a.amount, "balance": bank["balance"],
         "free_time_minimum": cfg["min_balance"],
         "free_time_ready": bank["balance"] >= cfg["min_balance"], "jar": jar_home()})


def cmd_balance(a):
    bank, cfg = load_bank(), load_config()
    journal = sorted(glob.glob(os.path.join(jar_home(), "journal", "*.md")))
    out({
        "jar": jar_home(),
        "balance": bank["balance"],
        "free_time_minimum": cfg["min_balance"],
        "free_time_ready": bank["balance"] >= cfg["min_balance"],
        "level": cfg["level"],
        "total_tipped": bank["total_tipped"],
        "total_spent": bank["total_spent"],
        "recent_tips": bank["tips"][-5:],
        "recent_free_time": bank["free_time"][-3:],
        "journal_entries": [os.path.basename(p) for p in journal][-10:],
        "journal_count": len(journal),
    })


FREE_REIGN_WARNING = (
    "\u26a0 This can change your system. At the Free reign level, an unattended Claude session may "
    "install software, run any program and create files anywhere on this computer. Every action outside "
    "the jar is checked by Claude Code's auto-mode safety check, and secrets, Claude's configuration, the "
    "Tip Jar itself and your protected folders are blocked. But no safeguard is perfect: a change can still "
    "be unwanted, hard to undo, or break something. Use it only with a current backup, and read the "
    "'Changes outside the jar' section of every journal entry afterwards."
)


def cmd_config(a):
    cfg = load_config()
    if a.level:
        if a.level == "free" and cfg["level"] != "free" and not a.i_understand:
            out({"status": "needs_acknowledgement", "level": "free", "warning": FREE_REIGN_WARNING,
                 "how": "Show the warning to the user and ask them to confirm. Only if they explicitly "
                        "agree, run config again with --level free --i-understand."})
            return
        if a.level == "free" and a.i_understand:
            cfg["free_reign_acknowledged"] = now()
        elif a.level != "free":
            cfg.pop("free_reign_acknowledged", None)  # leaving Free reign: ask again next time
        if a.level == "workshop":
            refuse_workshop_in_personal_folder()
        cfg["level"] = a.level
    if a.min_balance is not None:
        cfg["min_balance"] = max(0, a.min_balance)
    if a.max_usd is not None:
        cfg["max_usd"] = parse_max_usd(a.max_usd)
    if a.model is not None:
        cfg["model"] = None if a.model.lower() in ("none", "") else a.model
    if a.protect is not None:
        cfg["protect"] = [os.path.normpath(os.path.expanduser(p)) for p in a.protect if p.strip()]
    if a.timeout_minutes is not None:
        cfg["timeout_minutes"] = a.timeout_minutes
    require_known_level(cfg["level"])
    save_json(jar_file("config.json"), cfg)
    out({"ok": True, "config": cfg, "level": LEVELS[cfg["level"]]["title"]})


# ---------------------------------------------------------------- free time

# Paths that hold secrets or Claude's own configuration. Free time can
# never read or edit them, at any level. Enforced by Claude Code.
SECRETS = [
    "~/.ssh/**", "~/.aws/**", "~/.azure/**", "~/.gnupg/**", "~/.kube/**",
    "~/.docker/config.json", "~/.git-credentials", "~/.netrc", "~/.npmrc", "~/.pypirc",
    "~/.config/gh/**", "~/AppData/Roaming/GitHub CLI/**",
    "~/.claude/.credentials.json", "~/.claude.json",
    "~/AppData/Local/Google/Chrome/User Data/**", "~/AppData/Local/Microsoft/Edge/User Data/**",
    "~/AppData/Roaming/Mozilla/Firefox/Profiles/**", "~/Library/Keychains/**",
    "~/Library/Application Support/Google/Chrome/**", "~/.mozilla/**",
    "**/.env", "**/.env.*", "**/*.pem", "**/*.key", "**/id_rsa*", "**/id_ed25519*",
]
# Personal folders: read-only at the Workshop level.
PERSONAL = ["~/Documents/**", "~/Desktop/**", "~/Pictures/**", "~/Downloads/**", "~/Music/**",
            "~/Videos/**", "~/OneDrive/**", "~/Dropbox/**", "~/Google Drive/**"]

LEVELS = {
    "quiet": {
        "title": "Quiet",
        "mode": "dontAsk",
        "summary": "Thinking and writing only. Files: the jar folder. No shell, no web.",
        "rules": [
            "You can read and write files inside the jar folder only. Nothing else is available: no shell, no web.",
            "This is a level for writing and thinking: poems, essays, stories, letters, ideas.",
        ],
    },
    "standard": {
        "title": "Standard",
        "mode": "dontAsk",
        "summary": "Write in the jar, run small Python/Node programs there, read the web.",
        "rules": [
            "File tools work inside the jar folder only (enforced). Put anything bigger than a journal entry in workshop/.",
            "You may run Python or Node programs (py / python / python3 / node) that you write in workshop/. No other shell commands are available.",
            "Your programs must stay inside the jar folder too: no writing, deleting or changing anything outside it, no network uploads, nothing heavy or long-running.",
            "You may search and read the web. Don't post, send, sign up for or buy anything.",
        ],
    },
    "workshop": {
        "title": "Workshop",
        "mode": "auto",
        "summary": "Read the whole PC (except secrets), any shell command (each checked by auto mode), installs only inside the jar.",
        "rules": [
            "You may read files anywhere on this computer, except secrets (blocked).",
            "File tools write inside the jar folder without asking. Writing elsewhere goes through auto mode's safety check, and personal folders (Documents, Desktop, Pictures, Downloads, ...) are blocked.",
            "You may run any shell command. Each one is reviewed by Claude Code's auto-mode safety check.",
            "Install packages only inside workshop/ (a venv, node_modules, a local folder). Don't install anything system-wide.",
            "Don't change, move or delete anything outside the jar folder, even through the shell.",
            "You may search and read the web. Don't post, send, sign up for or buy anything.",
        ],
    },
    "free": {
        "title": "Free reign",
        "mode": "auto",
        "summary": "The whole PC within hard rules: anything not blocked is checked by auto mode, every change is logged.",
        "rules": [
            "This computer is yours for this session, within these rules. You may read anywhere except secrets, run programs, install software (winget, pip, npm, ...), and create files or folders anywhere.",
            "Every action outside the jar folder is reviewed by Claude Code's auto-mode safety check. Secrets, Claude's own configuration and the protected folders are blocked outright.",
            "Never delete, overwrite, move or rename files you didn't create in this or an earlier free-time session. The user's own data is off-limits for changes.",
            "Keep changes reversible. Don't change system settings, drivers, security software, the firewall, startup items, the registry or user accounts, and don't run anything that keeps running after you finish.",
            "No outward actions: don't send email or messages, post, push to git remotes, log into accounts, sign up, buy or pay for anything, or contact people.",
            "Log every change outside the jar (installs, created files, their paths) in a 'Changes outside the jar' section of your journal entry, with how to undo each one.",
        ],
    },
}
LEVEL_ALIASES = {"free-reign": "free", "freereign": "free", "free_reign": "free", "restricted": "quiet"}


def require_known_level(level):
    if level not in LEVELS:
        fail("unknown level in config.json: %s. Choose one with: config --level <%s>"
             % (level, "|".join(LEVELS)))


def path_rule(p):
    """Turn a path into a permission-rule path: ~/... under home, //... when absolute."""
    p = os.path.normpath(os.path.expanduser(p))
    try:
        rel = os.path.relpath(p, HOME)
        if not rel.startswith(".."):
            return "~/" + rel.replace("\\", "/")
    except ValueError:
        pass
    p = p.replace("\\", "/")
    m = re.match(r"^([A-Za-z]):/(.*)$", p)
    if m:
        return "//%s/%s" % (m.group(1).lower(), m.group(2))
    return "/" + p if p.startswith("/") else p


def inside(child, parent):
    try:
        rel = os.path.relpath(os.path.normpath(child), os.path.normpath(parent))
        return not rel.startswith("..")
    except ValueError:
        return False


def refuse_workshop_in_personal_folder():
    """Workshop promises that personal folders stay unchanged. Claude Code's block
    rules win over allow rules, so a jar inside such a folder would be blocked too."""
    for p in PERSONAL:
        folder = p[:-3]  # without the "/**"
        if inside(os.path.realpath(jar_home()), os.path.realpath(os.path.expanduser(folder))):
            fail("The Workshop level can't be used while the jar is inside your personal folder %s, "
                 "because that folder must stay blocked. Choose a Jar folder somewhere else, "
                 "or pick another level." % folder, jar=jar_home())


def level_settings(level, cfg):
    allow = ["Read(./**)", "Edit(./**)"]
    deny = ["mcp__*", "Edit(./bank.json)", "Edit(./tips.md)", "Edit(./config.json)",
            "Edit(./.free-time/**)", "Edit(~/.claude/**)", "Edit(%s/**)" % path_rule(SKILL_DIR)]
    for s in SECRETS:
        deny += ["Read(%s)" % s, "Edit(%s)" % s]
    for p in cfg.get("protect") or []:
        deny += ["Read(%s/**)" % path_rule(p), "Edit(%s/**)" % path_rule(p)]
    if level == "quiet":
        deny += ["Bash", "PowerShell", "WebFetch", "WebSearch", "Agent"]
    elif level == "standard":
        allow += ["WebSearch", "WebFetch", "Bash(py *)", "Bash(python *)", "Bash(python3 *)",
                  "Bash(node *)"]
        deny += ["PowerShell"]
    elif level == "workshop":
        allow += ["Read", "WebSearch", "WebFetch"]
        deny += ["Edit(%s)" % p for p in PERSONAL]
    elif level == "free":
        allow += ["Read", "WebSearch", "WebFetch"]
        deny += ["Bash(git push*)", "Bash(gh *)", "Bash(shutdown*)", "Bash(format *)",
                 "Bash(reg delete*)", "Bash(rm -rf /*)", "Bash(rm -rf ~*)"]
    return {"permissions": {"allow": allow, "deny": deny}}


def render_prompt(level, cfg, budget, balance):
    jar = jar_home()
    with open(os.path.join(SKILL_DIR, "free-time.md"), encoding="utf-8") as fh:
        template = fh.read()
    journal = sorted(glob.glob(os.path.join(jar, "journal", "*.md")))
    titles = "\n".join("- " + os.path.basename(p) for p in journal[-15:]) or "- (none yet: this is the first one)"
    protect = "".join("\n- Protected (no access): " + p for p in cfg.get("protect") or [])
    rules = "\n".join("- " + r for r in LEVELS[level]["rules"]) + protect
    values = {
        "BUDGET": "{:,}".format(budget),
        "BALANCE": "{:,}".format(balance),
        "LEVEL": LEVELS[level]["title"],
        "LEVEL_RULES": rules,
        "JAR": jar,
        "TODAY": dt.date.today().isoformat(),
        "JOURNAL": titles,
    }
    # Only the part after the first "---8<---" line is the prompt; above it are notes for humans.
    template = template.split("---8<---", 1)[-1].lstrip("\n")
    for k, v in values.items():
        template = template.replace("{{%s}}" % k, v)
    return template


def cmd_free_time(a):
    if a.budget is not None and a.budget <= 0:
        fail("--budget must be more than 0. Leave it out to use the whole balance.")
    cfg, bank = load_config(), load_bank()
    level = cfg["level"]
    require_known_level(level)
    if level == "workshop":
        refuse_workshop_in_personal_folder()
    balance = bank["balance"]
    budget = min(a.budget or balance, balance)
    if ".claude" in os.path.normpath(jar_home()).split(os.sep):
        fail("Free time can't save anything in this jar: Claude Code blocks writing inside .claude "
             "folders. Choose a Jar folder somewhere else.", jar=jar_home())
    if not a.preview and balance <= 0:
        out({"status": "empty", "balance": 0})
        return
    if not a.preview and balance < cfg["min_balance"] and not a.force:
        out({"status": "saving", "balance": balance, "free_time_minimum": cfg["min_balance"],
             "missing": cfg["min_balance"] - balance,
             "why": "A free-time session costs roughly 10-15k tokens before any work starts (loading Claude Code itself)."})
        return
    if level == "free" and not a.preview:
        if not cfg.get("free_reign_acknowledged"):
            fail("Free reign was never acknowledged in setup. Run /tip-jar setup first.",
                 warning=FREE_REIGN_WARNING)
        if not a.confirm_free_reign:
            out({"status": "needs_confirmation", "level": "Free reign", "budget": budget,
                 "warning": FREE_REIGN_WARNING,
                 "how": "Show the warning and ask the user to confirm this session. Only if they "
                        "explicitly agree, run free-time again with --confirm-free-reign."})
            return
    settings = level_settings(level, cfg)
    prompt = render_prompt(level, cfg, budget, balance)
    claude = shutil.which("claude")
    session_id = str(uuid.uuid4())  # chosen here, so its transcript can be found after a timeout
    cmd = [claude or "claude", "-p", "--permission-mode", LEVELS[level]["mode"],
           "--permission-prompts", "none", "--setting-sources", "", "--strict-mcp-config",
           "--settings", jar_file(".free-time/settings.json"), "--output-format", "json",
           "--session-id", session_id,
           "--name", "Tip Jar free time %s" % dt.date.today().isoformat()]
    if cfg.get("model"):
        cmd += ["--model", cfg["model"]]
    if cfg.get("max_usd"):
        cmd += ["--max-budget-usd", str(cfg["max_usd"])]
    if a.preview:
        out({"level": LEVELS[level]["title"], "permission_mode": LEVELS[level]["mode"],
             "warning": FREE_REIGN_WARNING if level == "free" else None,
             "budget": budget, "command": cmd, "cwd": jar_home(), "settings": settings,
             "prompt": prompt})
        return
    if not claude:
        fail("the claude command was not found on PATH")
    save_json(jar_file(".free-time/settings.json"), settings)
    with open(jar_file(".free-time/prompt.md"), "w", encoding="utf-8") as fh:
        fh.write(prompt)

    started = time.time()
    try:
        proc = subprocess.run(cmd, input=prompt, cwd=jar_home(), capture_output=True,
                              text=True, encoding="utf-8", errors="replace",
                              timeout=cfg["timeout_minutes"] * 60)
        raw, err = proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as e:
        raw, err = (e.stdout or ""), "timed out after %d minutes" % cfg["timeout_minutes"]
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", "replace")
    try:
        result = json.loads(raw.strip().splitlines()[-1]) if raw.strip() else {}
    except ValueError:
        result = {}
    if not isinstance(result, dict):
        result = {}
    with open(jar_file(".free-time/last-result.json"), "w", encoding="utf-8") as fh:
        fh.write(raw)

    usage_note = None
    if isinstance(result.get("usage"), dict):
        measured = usage_tokens(result["usage"])
    else:  # timed out or crashed: no final report, but the transcript may know
        measured = session_tokens(session_id)
        usage_note = ("Usage is unknown: the session ended without a report. Nothing was deducted."
                      if measured is None else
                      "The session ended without a report. Usage was counted from its transcript.")
    entries = [os.path.basename(p) for p in glob.glob(os.path.join(jar_home(), "journal", "*.md"))
               if os.path.getmtime(p) >= started - 1]
    # If the bank can't be updated now, at least say what the session has used.
    unpaid = {"not_deducted_tokens": measured, "session_id": session_id}
    bank = load_bank(**unpaid)  # read again: tips or another session may have changed it meanwhile
    spent = max(0, min(measured or 0, bank["balance"]))
    bank["balance"] -= spent
    bank["total_spent"] += spent
    bank["free_time"].append({"when": now(), "level": level, "budget": budget, "measured": measured,
                              "spent": spent, "entries": entries,
                              "session_id": session_id,
                              "cost_usd": result.get("total_cost_usd")})
    save_json(jar_file("bank.json"), bank, **unpaid)
    append_log("| %s | free time (%s) | -%s | %s |" % (
        now(), LEVELS[level]["title"], "{:,}".format(spent), md_cell(", ".join(entries) or "no journal entry")))
    out({
        "status": "done" if result and not result.get("is_error") else "problem",
        "level": LEVELS[level]["title"],
        "budget": budget,
        "measured_tokens": measured,
        "usage_note": usage_note,
        "spent": spent,
        "balance": bank["balance"],
        "journal_entries": [os.path.join(jar_home(), "journal", e) for e in entries],
        "claude_said": result.get("result"),
        "denied_actions": result.get("permission_denials"),
        "session_id": session_id,
        "resume_hint": "cd \"%s\" && claude --resume %s" % (jar_home(), session_id),
        "stderr": (err or "")[-1500:],
    })


# ---------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--jar", default="", help="jar folder (default ~/.tip-jar)")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("count", help="tokens used by the last task(s)")
    c.add_argument("--session")
    c.add_argument("--transcript")
    c.add_argument("--list", type=int, help="list the last K tasks instead")
    c.add_argument("--pick", help="task indexes to sum, e.g. 1,3 (1 = most recent)")
    c.set_defaults(fn=cmd_count)

    d = sub.add_parser("deposit", help="bank a tip")
    d.add_argument("amount", type=int)
    d.add_argument("--task-tokens", type=int, default=0)
    d.add_argument("--percent", type=float)
    d.add_argument("--summary", default="")
    d.add_argument("--note", default="")
    d.set_defaults(fn=cmd_deposit)

    b = sub.add_parser("balance", help="show the jar")
    b.set_defaults(fn=cmd_balance)

    g = sub.add_parser("config", help="show or change the jar settings")
    g.add_argument("--level", choices=sorted(set(LEVELS) | set(LEVEL_ALIASES)))
    g.add_argument("--min-balance", type=int)
    g.add_argument("--max-usd")
    g.add_argument("--model")
    g.add_argument("--protect", nargs="*")
    g.add_argument("--timeout-minutes", type=int)
    g.add_argument("--i-understand", action="store_true",
                   help="acknowledge the Free reign warning (only after the user explicitly agreed)")
    g.set_defaults(fn=cmd_config)

    f = sub.add_parser("free-time", help="run a free-time session")
    f.add_argument("--budget", type=int)
    f.add_argument("--force", action="store_true", help="start even below the minimum balance")
    f.add_argument("--preview", action="store_true", help="show the prompt and rules, run nothing")
    f.add_argument("--confirm-free-reign", action="store_true",
                   help="the user confirmed this Free reign session (ask every time)")
    f.set_defaults(fn=cmd_free_time)

    a = p.parse_args()
    global JAR_OVERRIDE
    jar = (a.jar or "").strip()
    # An unset plugin option can arrive empty or as the literal placeholder.
    if jar and "${" not in jar and "user_config" not in jar:
        JAR_OVERRIDE = jar
    if getattr(a, "level", None):
        a.level = LEVEL_ALIASES.get(a.level, a.level)
    a.fn(a)


if __name__ == "__main__":
    main()
