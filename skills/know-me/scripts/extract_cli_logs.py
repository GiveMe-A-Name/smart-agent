#!/usr/bin/env python3
"""Extract recent, visible conversation turns from local CLI transcripts.
Sessions are considered round-robin (agy, claude, codex), newest first within
each CLI. A session that cannot fit the remaining total budget is skipped.
"""

import argparse
from datetime import datetime, timedelta, timezone
from itertools import zip_longest
import json
import os
from pathlib import Path
import re
import stat
import sys


SOURCES = {
    "claude": ("~/.claude/projects", "*/*.jsonl"),
    "codex": ("~/.codex/sessions", "**/*.jsonl"),
    "agy": ("~/.gemini/antigravity-cli/brain", "*/.system_generated/logs/transcript.jsonl"),
}
CODEX_INTERNAL = re.compile(
    r"<(codex_internal_context|environment_context|INSTRUCTIONS|permissions|collaboration_mode|turn_aborted)"
    r"\b[^>]*>.*?</\1>", re.I | re.S,
)
AGENTS_HEADING = re.compile(r"^#\s*AGENTS\.md instructions for [^\n]*", re.M)
REQUEST = re.compile(r"<USER_REQUEST>(.*?)</USER_REQUEST>", re.S)
AGY_INTERNAL = re.compile(r"<(ADDITIONAL_METADATA|SYSTEM_MESSAGE)>.*?</\1>", re.S)
WORKSPACE = re.compile(r"(?:\bWorkspace:|Command Working Directory:|Active Workspaces:\s*\n-)\s*(\S+)")
FENCE = re.compile(r"```.*?```", re.S)


def string(value):
    return value if isinstance(value, str) else ""


def blocks(content, kind, plain_items=False):
    if not isinstance(content, list):
        return string(content)
    parts = []
    for item in content:
        if isinstance(item, dict) and item.get("type") == kind:
            parts.append(string(item.get("text")))
        elif plain_items and isinstance(item, str):
            parts.append(item)
    return "\n".join(parts)


def message(cli, obj, payload):
    """Allowlist visible content only; return raw user text for the privacy check."""
    kind = obj.get("type")
    if cli == "claude" and kind in ("user", "assistant"):
        msg = obj.get("message")
        if isinstance(msg, dict):
            return kind, blocks(msg.get("content"), "text")
    if cli == "codex" and kind == "response_item" and payload.get("type") == "message":
        role = payload.get("role")
        if role in ("user", "assistant"):
            block = "input_text" if role == "user" else "output_text"
            return role, blocks(payload.get("content"), block, plain_items=True)
    if cli == "agy":
        if kind == "USER_INPUT" and obj.get("source") == "USER_EXPLICIT":
            return "user", string(obj.get("content"))
        if kind == "PLANNER_RESPONSE":
            return "assistant", string(obj.get("content"))
    return None, ""


def clean(cli, role, text, limit):
    if cli == "codex" and role == "user":
        text = AGENTS_HEADING.sub("", CODEX_INTERNAL.sub(" ", text))
    if cli == "agy" and role == "user":
        requests = REQUEST.findall(text)
        text = "\n".join(requests) if requests else AGY_INTERNAL.sub(" ", text)

    def shorten(match):
        size = len(match[0])
        return f"[code block omitted: {size} chars]" if size > 300 else match[0]

    text = FENCE.sub(shorten, text)
    text = "\n".join(re.sub(r"\s+", " ", line).strip() for line in text.splitlines())
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) > limit:
        return text[:limit - 1] + "…" if limit else ""
    return text


def timestamp(value, fallback):
    if value is None or value == "":
        return fallback
    try:
        # Python 3.8–3.10 accept only 3 or 6 fractional digits, unlike RFC 3339.
        iso = string(value).replace("Z", "+00:00")
        iso = re.sub(r"[.,](\d+)", lambda m: "." + m[1][:6].ljust(6, "0"), iso)
        dt = datetime.fromisoformat(iso)
        return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (ValueError, OverflowError):
        return None


def records(path):
    with path.open("rb") as stream:
        for line in stream:
            try:
                obj = json.loads(line)
            except (ValueError, UnicodeError, RecursionError):
                continue
            if isinstance(obj, dict):
                yield obj


def read_session(cli, path, mtime, start, end, args, excluded):
    session_id = path.parents[2].name if cli == "agy" else path.stem
    meta_id = fallback_id = cwd = fallback_cwd = ""
    turns = []
    latest = None
    for obj in records(path):
        kind = obj.get("type")
        payload = obj.get("payload")
        if not isinstance(payload, dict):
            payload = {}
        if cli == "claude":
            cwd = cwd or string(obj.get("cwd")).strip()
        elif cli == "codex":
            fallback_id = fallback_id or string(obj.get("session_id"))
            if kind == "session_meta":
                roots = payload.get("runtime_workspace_roots")
                root = string(roots[0]) if isinstance(roots, list) and roots else ""
                cwd = cwd or string(payload.get("cwd")).strip() or root
                meta_id = meta_id or string(payload.get("id")) or string(payload.get("session_id"))
            elif kind == "turn_context":
                fallback_cwd = fallback_cwd or string(payload.get("cwd"))
        elif kind == "SYSTEM_MESSAGE" and not cwd:
            match = WORKSPACE.search(string(obj.get("content")))
            cwd = match[1] if match else ""

        role, text = message(cli, obj, payload)
        if not text:
            continue
        # Scan even out-of-window turns, before stripping wrappers, fences or tails.
        if role == "user" and "#no-memory" in text.lower():
            return None
        key = "created_at" if cli == "agy" else "timestamp"
        when = timestamp(obj.get(key), mtime)
        if when is None or not start <= when <= end:
            continue
        limit = args.max_user_chars if role == "user" else args.max_assistant_chars
        text = clean(cli, role, text, limit)
        if text:
            turns.append({"role": role, "text": text})
            latest = max(latest or when, when)

    session_id = meta_id or fallback_id or session_id
    if session_id in excluded or not any(t["role"] == "user" for t in turns):
        return None
    cwd = cwd or fallback_cwd
    try:
        repo = os.path.realpath(cwd) if cwd else None
    except (OSError, ValueError):
        repo = None
    if args.repo and (not repo or os.path.commonpath((args.repo, repo)) != args.repo):
        return None
    return latest, dict(date=latest.date().isoformat(), cli=cli, repo=repo,
                        session_id=session_id, turns=turns)


def collect(args, start, end, excluded):
    groups = []
    threshold = start.timestamp() - 2 * 86400
    for cli, (_, pattern) in sorted(SOURCES.items()):
        sessions = []
        root = Path(getattr(args, cli + "_dir")).expanduser()
        for path in root.glob(pattern):
            try:
                info = path.stat()
                if info.st_mtime < threshold or not stat.S_ISREG(info.st_mode):
                    continue
                mtime = datetime.fromtimestamp(info.st_mtime, timezone.utc)
                entry = read_session(cli, path, mtime, start, end, args, excluded)
                if entry:
                    latest, session = entry
                    # Keep only the budgeted rendering while scanning the other files.
                    render = compact if args.format == 'json' else markdown
                    body = render_session(session, render, args.max_session_chars)
                    sessions.append((latest, session['session_id'], path, (cli, body)))
            except OSError:
                continue  # Disappeared or unreadable; never emit a partially read file.
        groups.append([s for _, _, _, s in sorted(sessions, reverse=True)])
    return [s for row in zip_longest(*groups) for s in row if s is not None]


def compact(obj):
    text = json.dumps(obj, separators=(",", ":"), ensure_ascii=False)
    # An escaped lone surrogate in a log has no UTF-8 representation; keep it escaped.
    return re.sub(r"[\ud800-\udfff]", lambda m: "\\u%04x" % ord(m[0]), text)


def markdown(s):
    title = f"## [{s['date']}] [{s['cli']}] [{s['repo'] or 'unknown'}] ({s['session_id']})"
    lines = [title] + [f"{t['role'].title()}: {t['text']}" for t in s['turns']]
    if 'note' in s:
        lines.append(s['note'])
    return "\n".join(lines)


def render_session(session, render, limit):
    """Render the earliest turns that fit, reserving space for a real user turn."""
    if not limit:
        return render(session)
    turns = session['turns']

    def pack(kept):
        s = dict(session, turns=kept)
        dropped = len(turns) - len(kept)
        if dropped:
            s['note'] = f"... ({dropped} turns omitted)"
        return render(s)

    def largest_fit(low, high, build):
        best = None
        while low <= high:
            n = (low + high) // 2
            body = build(n)
            if len(body) <= limit:
                best, low = body, n + 1
            else:
                high = n - 1
        return best

    first = next(i for i, t in enumerate(turns) if t['role'] == 'user')
    # Drop a leading assistant preamble only if it would crowd out the first user.
    for start in ((0, first) if first else (0,)):
        end, chars = start, 0
        while end < len(turns):
            chars += len(turns[end]['text']) + 1  # lower bound on serialized size
            if chars > limit:
                break
            end += 1
        if end <= first:
            continue
        # Check the longest candidate separately: its omissions note may disappear.
        body = pack(turns[start:end])
        if len(body) <= limit:
            return body
        body = largest_fit(first + 1, end - 1, lambda n: pack(turns[start:n]))
        if body is not None:
            return body

    text = turns[first]['text']
    body = largest_fit(1, min(len(text) - 1, limit),
                       lambda n: pack([dict(role='user', text=text[:n] + '…')]))
    if body is None:  # A single character may fit without the ellipsis.
        body = pack([dict(role='user', text=text[0])])
    return body if len(body) <= limit else None


def digest(sessions, window, args):
    as_json = args.format == "json"
    separator = "," if as_json else "\n\n"
    counts = dict.fromkeys(SOURCES, 0)

    def frame(omitted):
        if as_json:
            meta = dict(window=window, repo=args.repo, counts=counts, omitted=omitted)
            return compact(meta)[:-1] + ',"sessions":[', "]}\n"
        totals = ", ".join(f"{cli}={n}" for cli, n in counts.items())
        return f"# {window} UTC | repo: {args.repo or 'all'} | {totals} | omitted={omitted}\n\n", "\n"

    # Budget the serialized envelope, separators and final newline, not just the text.
    bodies = []
    used = 0
    for cli, body in sessions:
        if body is None:  # Even metadata, omission note and one user snippet cannot fit.
            continue
        counts[cli] += 1
        prefix, suffix = frame(len(sessions) - len(bodies) - 1)
        cost = len(body) + (len(separator) if bodies else 0)
        if len(prefix) + used + cost + len(suffix) > args.max_chars:
            counts[cli] -= 1
            continue
        bodies.append(body)
        used += cost
    omitted = len(sessions) - len(bodies)
    prefix, suffix = frame(omitted)
    if len(prefix) + len(suffix) > args.max_chars:
        minimal = compact({"omitted": omitted}) if as_json else f"omitted={omitted}\n"
        return minimal if len(minimal) <= args.max_chars else ("{}" if as_json else "")
    return prefix + separator.join(bodies) + suffix


def nonnegative(value):
    n = int(value)
    if n < 0:
        raise argparse.ArgumentTypeError("must be nonnegative")
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--days", type=nonnegative, default=30, help="rolling UTC window in days")
    parser.add_argument("--repo", help="restrict to this workspace and its descendants")
    parser.add_argument("--max-chars", type=nonnegative, default=60000, help="total output character budget")
    parser.add_argument("--max-session-chars", type=nonnegative, default=2500,
                        help="rendered character cap per session; keep earliest turns (0 = unlimited)")
    parser.add_argument("--max-user-chars", type=nonnegative, default=1200, help="character cap per user turn")
    parser.add_argument("--max-assistant-chars", type=nonnegative, default=300, help="character cap per reply")
    parser.add_argument("--exclude-file", type=Path, help="file of session IDs to omit, one per line")
    for cli, (root, _) in SOURCES.items():
        parser.add_argument(f"--{cli}-dir", default=root, help=f"{cli} transcript root")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown", help="digest format")
    args = parser.parse_args()
    if args.format == "json" and args.max_chars < 2:
        parser.error("JSON output requires a budget of at least two characters")
    if args.repo:
        args.repo = os.path.realpath(os.path.expanduser(args.repo))
    excluded = set()
    if args.exclude_file:
        try:
            lines = args.exclude_file.expanduser().read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as exc:
            parser.error(f"cannot read exclusion list: {exc}")
        excluded = {s for s in map(str.strip, lines) if s and not s.startswith("#")}
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=args.days)
    sessions = collect(args, start, end, excluded)
    sys.stdout.write(digest(sessions, f"{start.date()}..{end.date()}", args))


if __name__ == "__main__":
    main()
