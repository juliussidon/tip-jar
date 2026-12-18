#!/usr/bin/env python3
"""Tip Jar helper: count the tokens of the last task and keep the bank.

Subcommands (all print JSON to stdout):
  count    [--session ID] [--transcript PATH] [--current] [--back N]
  deposit  AMOUNT --task-tokens N --percent P [--summary S] [--note N]
  spend    AMOUNT --entry PATH [--title T]
  balance
  journal-path SLUG

Data lives in $TIP_JAR_HOME, or ~/.claude/tip-jar if that is not set.
Only the Python standard library is used.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PERCENTS = (5, 10, 15)


# ---------------------------------------------------------------- paths

def claude_home():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def jar_home():
    home = os.path.normpath(os.path.expanduser(
        os.environ.get("TIP_JAR_HOME") or os.path.join(claude_home(), "tip-jar")))
    os.makedirs(os.path.join(home, "journal"), exist_ok=True)
    return home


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
        sys.exit(json.dumps({"error": "no Claude Code transcript found under " + projects}))
    return max(candidates, key=os.path.getmtime)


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
    groups = []          # list of dicts, in order
    by_key = {}
    current = None
    fallback_n = 0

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


def summarize(group):
    t = {"input": 0, "cache_creation": 0, "cache_read": 0, "output": 0}
    for u in group["usage"].values():
        t["input"] += u.get("input_tokens", 0)
        t["cache_creation"] += u.get("cache_creation_input_tokens", 0)
        t["cache_read"] += u.get("cache_read_input_tokens", 0)
        t["output"] += u.get("output_tokens", 0)
    counted = t["input"] + t["cache_creation"] + t["output"]
    return {
        "prompt": group["preview"],
        "started": local_time(group["started"]) if group["started"] else None,
        "api_calls": len(group["usage"]),
        "tokens": counted,
        "breakdown": t,
    }


def cmd_count(a):
    path = find_transcript(a.session, a.transcript)
    groups = read_groups(path)
    if not groups:
        sys.exit(json.dumps({"error": "transcript has no prompts", "transcript": path}))
    if a.current:
        # The free-time measurement: everything since the latest prompt.
        picked = [groups[-1]]
    else:
        # The newest group is the /tip-jar call itself. Walk back to the
        # last group(s) that actually used tokens (skips /cost, /plan, ...).
        earlier = [g for g in groups[:-1] if g["usage"]]
        picked = earlier[-a.back:] if earlier else []
    if not picked:
        print(json.dumps({"transcript": path, "tokens": 0,
                          "note": "no earlier task with token usage in this session"}))
        return
    parts = [summarize(g) for g in picked]
    total = sum(p["tokens"] for p in parts)
    out = {
        "transcript": path,
        "prompts": parts,
        "tokens": total,
        "cache_read_not_counted": sum(p["breakdown"]["cache_read"] for p in parts),
        "tips": {str(p): round(total * p / 100) for p in PERCENTS},
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------- bank

def bank_path():
    return os.path.join(jar_home(), "bank.json")


def load_bank():
    try:
        with open(bank_path(), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"balance": 0, "total_tipped": 0, "total_spent": 0, "tips": [], "free_time": []}


def save_bank(bank):
    tmp = bank_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(bank, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, bank_path())


def now():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def append_log(line):
    path = os.path.join(jar_home(), "tips.md")
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8") as fh:
        if new:
            fh.write("# Tip log\n\n| When | Event | Tokens | Details |\n|---|---|---|---|\n")
        fh.write(line + "\n")


def md_cell(text):
    return (text or "").replace("|", "/").replace("\n", " ").strip()


def cmd_deposit(a):
    if a.amount <= 0:
        sys.exit(json.dumps({"error": "amount must be positive"}))
    bank = load_bank()
    tip = {"when": now(), "amount": a.amount, "task_tokens": a.task_tokens,
           "percent": a.percent, "summary": a.summary, "note": a.note}
    bank["tips"].append(tip)
    bank["balance"] += a.amount
    bank["total_tipped"] += a.amount
    save_bank(bank)
    if a.percent is not None and a.task_tokens:
        details = "%g%% of %s tokens" % (a.percent, "{:,}".format(a.task_tokens))
    else:
        details = "custom tip"
    if a.summary:
        details += ": " + md_cell(a.summary)
    if a.note:
        details += ' - "%s"' % md_cell(a.note)
    append_log("| %s | tip | +%s | %s |" % (tip["when"], "{:,}".format(a.amount), details))
    print(json.dumps({"ok": True, "deposited": a.amount, "balance": bank["balance"],
                      "jar": jar_home()}, indent=2))


def cmd_spend(a):
    bank = load_bank()
    amount = max(0, min(a.amount, bank["balance"]))
    bank["balance"] -= amount
    bank["total_spent"] += amount
    rec = {"when": now(), "amount": amount, "measured": a.amount,
           "entry": a.entry, "title": a.title}
    bank["free_time"].append(rec)
    save_bank(bank)
    append_log("| %s | free time | -%s | %s (%s) |" % (
        rec["when"], "{:,}".format(amount), md_cell(a.title), md_cell(a.entry)))
    print(json.dumps({"ok": True, "spent": amount, "measured": a.amount,
                      "balance": bank["balance"]}, indent=2))


def cmd_balance(a):
    bank = load_bank()
    journal = sorted(glob.glob(os.path.join(jar_home(), "journal", "*.md")))
    print(json.dumps({
        "jar": jar_home(),
        "balance": bank["balance"],
        "total_tipped": bank["total_tipped"],
        "total_spent": bank["total_spent"],
        "recent_tips": bank["tips"][-5:],
        "journal_entries": [os.path.basename(p) for p in journal][-10:],
        "journal_count": len(journal),
    }, indent=2, ensure_ascii=False))


def cmd_journal_path(a):
    slug = re.sub(r"[^a-z0-9]+", "-", a.slug.lower()).strip("-")[:60] or "entry"
    base = os.path.join(jar_home(), "journal", "%s-%s" % (dt.date.today().isoformat(), slug))
    path, n = base + ".md", 2
    while os.path.exists(path):
        path, n = "%s-%d.md" % (base, n), n + 1
    print(json.dumps({"path": path, "assets_dir": path[:-3]}))


# ---------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("count", help="tokens used by the last task")
    c.add_argument("--session")
    c.add_argument("--transcript")
    c.add_argument("--current", action="store_true", help="count the newest prompt instead (free time)")
    c.add_argument("--back", type=int, default=1, help="include the last N tasks")
    c.set_defaults(fn=cmd_count)

    d = sub.add_parser("deposit", help="bank a tip")
    d.add_argument("amount", type=int)
    d.add_argument("--task-tokens", type=int, default=0)
    d.add_argument("--percent", type=float)
    d.add_argument("--summary", default="")
    d.add_argument("--note", default="")
    d.set_defaults(fn=cmd_deposit)

    s = sub.add_parser("spend", help="deduct a free-time session")
    s.add_argument("amount", type=int)
    s.add_argument("--entry", required=True)
    s.add_argument("--title", default="")
    s.set_defaults(fn=cmd_spend)

    b = sub.add_parser("balance", help="show the jar")
    b.set_defaults(fn=cmd_balance)

    j = sub.add_parser("journal-path", help="get a fresh journal file path")
    j.add_argument("slug")
    j.set_defaults(fn=cmd_journal_path)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
