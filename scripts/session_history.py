#!/usr/bin/env python3
"""session-history: searchable database of Claude Code conversation logs.

Ingests JSONL from ~/.claude/projects/, correlates with git history,
and provides search across sessions, tool calls, file operations,
and the reasoning behind changes.
"""

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

DEFAULT_DB = os.path.expanduser("~/.claude/session_history.db")
DEFAULT_LOGS = os.path.expanduser("~/.claude/projects")

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    project_path TEXT,
    start_time TEXT,
    branch TEXT,
    model TEXT,
    jsonl_path TEXT,
    last_ingested_byte INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS turns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT REFERENCES sessions(id),
    turn_index INTEGER,
    role TEXT,
    event_type TEXT,
    timestamp TEXT,
    uuid TEXT,
    parent_uuid TEXT
);
CREATE TABLE IF NOT EXISTS content_blocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn_id INTEGER REFERENCES turns(id),
    block_index INTEGER,
    block_type TEXT,
    content TEXT,
    tool_name TEXT,
    tool_input TEXT,
    tool_use_id TEXT
);
CREATE TABLE IF NOT EXISTS file_operations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    block_id INTEGER REFERENCES content_blocks(id),
    session_id TEXT REFERENCES sessions(id),
    operation TEXT,
    file_path TEXT,
    timestamp TEXT
);
CREATE TABLE IF NOT EXISTS git_commits (
    hash TEXT PRIMARY KEY,
    session_id TEXT,
    turn_id INTEGER,
    message TEXT,
    author TEXT,
    timestamp TEXT,
    branch TEXT,
    files_changed TEXT
);
CREATE INDEX IF NOT EXISTS idx_turns_session ON turns(session_id, turn_index);
CREATE INDEX IF NOT EXISTS idx_blocks_turn ON content_blocks(turn_id);
CREATE INDEX IF NOT EXISTS idx_blocks_tool ON content_blocks(tool_name);
CREATE INDEX IF NOT EXISTS idx_blocks_type ON content_blocks(block_type);
CREATE INDEX IF NOT EXISTS idx_blocks_tool_use_id ON content_blocks(tool_use_id);
CREATE INDEX IF NOT EXISTS idx_fileops_path ON file_operations(file_path);
CREATE INDEX IF NOT EXISTS idx_fileops_session ON file_operations(session_id);
CREATE INDEX IF NOT EXISTS idx_commits_session ON git_commits(session_id);
CREATE VIRTUAL TABLE IF NOT EXISTS content_fts USING fts5(content);
"""


def init_db(db_path):
    db = sqlite3.connect(db_path)
    db.executescript(SCHEMA)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA foreign_keys=ON")
    return db


def extract_file_ops(tool_name, tool_input):
    ops = []
    if not tool_input:
        return ops
    if isinstance(tool_input, str):
        try:
            tool_input = json.loads(tool_input)
        except (json.JSONDecodeError, TypeError):
            return ops
    if tool_name == "Read":
        p = tool_input.get("file_path", "")
        if p:
            ops.append(("read", p))
    elif tool_name == "Edit":
        p = tool_input.get("file_path", "")
        if p:
            ops.append(("edit", p))
    elif tool_name == "Write":
        p = tool_input.get("file_path", "")
        if p:
            ops.append(("write", p))
    elif tool_name == "Glob":
        p = tool_input.get("pattern", "")
        if p:
            ops.append(("glob", p))
    elif tool_name == "Grep":
        p = tool_input.get("path", "") or tool_input.get("pattern", "")
        if p:
            ops.append(("grep", p))
    elif tool_name == "Bash":
        cmd = tool_input.get("command", "")
        if "multiedit" in cmd:
            parts = cmd.split()
            for i, p in enumerate(parts):
                if p in ("read", "edit") and i > 0:
                    for arg in parts[i + 1:]:
                        if arg.startswith("-") or arg.startswith("<") or arg == "<<":
                            continue
                        if "/" in arg or re.search(r"\.(md|py|hy|json|sh|toml|txt)$", arg):
                            ops.append(("read" if p == "read" else "edit", arg))
                elif p in ("mv", "cp") and i > 0:
                    rest = [a for a in parts[i + 1:] if not a.startswith("-")]
                    if len(rest) >= 2:
                        ops.append((p, rest[0] + " -> " + rest[1]))
                elif p == "rm" and i > 0:
                    for arg in parts[i + 1:]:
                        if not arg.startswith("-"):
                            ops.append(("rm", arg))
        if "git commit" in cmd:
            ops.append(("git_commit", cmd[:200]))
        elif "git add" in cmd:
            ops.append(("git_add", cmd[:200]))
        elif "git push" in cmd:
            ops.append(("git_push", cmd[:200]))
    return ops


def ingest_session(db, jsonl_path):
    jsonl_path = str(jsonl_path)
    file_size = os.path.getsize(jsonl_path)
    row = db.execute(
        "SELECT id, last_ingested_byte FROM sessions WHERE jsonl_path = ?",
        (jsonl_path,)
    ).fetchone()
    if row:
        session_id, last_byte = row[0], row[1] or 0
        if last_byte >= file_size:
            return 0
    else:
        session_id, last_byte = None, 0
    with open(jsonl_path, "r") as f:
        if last_byte > 0:
            f.seek(last_byte)
        new_lines = f.readlines()
        new_byte_pos = f.tell()
    if not new_lines:
        return 0
    max_turn = -1
    if session_id:
        r = db.execute(
            "SELECT COALESCE(MAX(turn_index), -1) FROM turns WHERE session_id = ?",
            (session_id,)
        ).fetchone()
        max_turn = r[0]
    turn_index = max_turn + 1
    events_added = 0
    project_path = str(Path(jsonl_path).parent.name)
    for line in new_lines:
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        event_type = event.get("type", "")
        timestamp = event.get("timestamp", "")
        if session_id is None:
            session_id = event.get("sessionId", Path(jsonl_path).stem)
            db.execute(
                "INSERT OR IGNORE INTO sessions (id, project_path, start_time, branch, model, jsonl_path, last_ingested_byte) VALUES (?,?,?,?,?,?,0)",
                (session_id, project_path, timestamp, event.get("gitBranch", ""), "", jsonl_path),
            )
        if event_type == "assistant":
            msg = event.get("message", {})
            model = msg.get("model", "")
            if model:
                db.execute("UPDATE sessions SET model = ? WHERE id = ?", (model, session_id))
            branch = event.get("gitBranch", "")
            if branch:
                db.execute("UPDATE sessions SET branch = ? WHERE id = ?", (branch, session_id))
        role_map = {"queue-operation": "user", "assistant": "assistant", "user": "tool_result", "system": "system"}
        role = role_map.get(event_type)
        if not role:
            continue
        cursor = db.execute(
            "INSERT INTO turns (session_id, turn_index, role, event_type, timestamp, uuid, parent_uuid) VALUES (?,?,?,?,?,?,?)",
            (session_id, turn_index, role, event_type, timestamp, event.get("uuid", ""), event.get("parentUuid", "")),
        )
        turn_id = cursor.lastrowid
        turn_index += 1
        events_added += 1
        if event_type == "queue-operation":
            content = event.get("content", "")
            if content:
                db.execute(
                    "INSERT INTO content_blocks (turn_id, block_index, block_type, content) VALUES (?,0,?,?)",
                    (turn_id, "text", content),
                )
                db.execute("INSERT INTO content_fts (rowid, content) VALUES (?,?)", (db.execute("SELECT last_insert_rowid()").fetchone()[0], content))
        elif event_type == "assistant":
            message = event.get("message", {})
            for bi, block in enumerate(message.get("content", [])):
                if not isinstance(block, dict):
                    continue
                btype = block.get("type", "")
                if btype == "thinking":
                    text = block.get("thinking", "")
                    db.execute(
                        "INSERT INTO content_blocks (turn_id, block_index, block_type, content) VALUES (?,?,?,?)",
                        (turn_id, bi, "thinking", text),
                    )
                    db.execute("INSERT INTO content_fts (rowid, content) VALUES (?,?)", (db.execute("SELECT last_insert_rowid()").fetchone()[0], text))
                elif btype == "text":
                    text = block.get("text", "")
                    db.execute(
                        "INSERT INTO content_blocks (turn_id, block_index, block_type, content) VALUES (?,?,?,?)",
                        (turn_id, bi, "text", text),
                    )
                    db.execute("INSERT INTO content_fts (rowid, content) VALUES (?,?)", (db.execute("SELECT last_insert_rowid()").fetchone()[0], text))
                elif btype == "tool_use":
                    tool_name = block.get("name", "")
                    tool_input = block.get("input", {})
                    tool_use_id = block.get("id", "")
                    input_json = json.dumps(tool_input) if tool_input else ""
                    summary = "Tool: " + tool_name
                    c2 = db.execute(
                        "INSERT INTO content_blocks (turn_id, block_index, block_type, content, tool_name, tool_input, tool_use_id) VALUES (?,?,?,?,?,?,?)",
                        (turn_id, bi, "tool_use", summary, tool_name, input_json, tool_use_id),
                    )
                    block_id = c2.lastrowid
                    db.execute("INSERT INTO content_fts (rowid, content) VALUES (?,?)", (block_id, summary + " " + input_json))
                    for op, path in extract_file_ops(tool_name, tool_input):
                        db.execute(
                            "INSERT INTO file_operations (block_id, session_id, operation, file_path, timestamp) VALUES (?,?,?,?,?)",
                            (block_id, session_id, op, path, timestamp),
                        )
        elif event_type == "user":
            message = event.get("message", {})
            for bi, block in enumerate(message.get("content", [])):
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_result":
                    tool_use_id = block.get("tool_use_id", "")
                    result_content = ""
                    for sub in block.get("content", []):
                        if isinstance(sub, dict) and sub.get("type") == "text":
                            result_content += sub.get("text", "")
                        elif isinstance(sub, str):
                            result_content += sub
                    if len(result_content) > 10000:
                        result_content = result_content[:5000] + "\n...[truncated]...\n" + result_content[-2000:]
                    db.execute(
                        "INSERT INTO content_blocks (turn_id, block_index, block_type, content, tool_use_id) VALUES (?,?,?,?,?)",
                        (turn_id, bi, "tool_result", result_content, tool_use_id),
                    )
                    db.execute("INSERT INTO content_fts (rowid, content) VALUES (?,?)", (db.execute("SELECT last_insert_rowid()").fetchone()[0], result_content))
    db.execute("UPDATE sessions SET last_ingested_byte = ? WHERE id = ?", (new_byte_pos, session_id))
    db.commit()
    return events_added


def ingest_all(db, base_path, quiet=False):
    total = 0
    for jsonl in sorted(Path(base_path).rglob("*.jsonl")):
        if "subagents" in str(jsonl):
            continue
        n = ingest_session(db, jsonl)
        if n > 0:
            if not quiet:
                print("  " + jsonl.name + ": " + str(n) + " events", file=sys.stderr)
            total += n
    return total


def correlate_commits(db, repo_path="."):
    try:
        result = subprocess.run(
            ["git", "-C", repo_path, "log", "--all", "--format=%H|%aI|%s|%D", "--name-only"],
            capture_output=True, text=True, timeout=30,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return 0
    if result.returncode != 0:
        return 0
    commits, current = [], None
    for line in result.stdout.strip().split("\n"):
        if "|" in line and len(line.split("|")) >= 3:
            if current:
                commits.append(current)
            parts = line.split("|", 3)
            current = {"hash": parts[0], "timestamp": parts[1], "message": parts[2],
                        "refs": parts[3] if len(parts) > 3 else "", "files": []}
        elif line.strip() and current:
            current["files"].append(line.strip())
    if current:
        commits.append(current)
    added = 0
    for c in commits:
        if db.execute("SELECT 1 FROM git_commits WHERE hash = ?", (c["hash"],)).fetchone():
            continue
        session_row = db.execute(
            "SELECT s.id, t.id FROM sessions s JOIN turns t ON t.session_id = s.id "
            "WHERE t.timestamp <= ? AND t.timestamp >= datetime(?, '-2 hours') "
            "ORDER BY t.timestamp DESC LIMIT 1",
            (c["timestamp"], c["timestamp"]),
        ).fetchone()
        sid = session_row[0] if session_row else None
        tid = session_row[1] if session_row else None
        branch = ""
        if c["refs"]:
            for ref in c["refs"].split(","):
                ref = ref.strip()
                if ref.startswith("HEAD -> "):
                    branch = ref[8:]
                elif "/" in ref and not ref.startswith("tag:"):
                    branch = ref
        db.execute(
            "INSERT OR IGNORE INTO git_commits (hash, session_id, turn_id, message, timestamp, branch, files_changed) VALUES (?,?,?,?,?,?,?)",
            (c["hash"], sid, tid, c["message"], c["timestamp"], branch, json.dumps(c["files"])),
        )
        added += 1
    db.commit()
    return added


def cmd_search(db, text, limit=20):
    rows = db.execute(
        "SELECT cb.id, cb.block_type, cb.content, cb.tool_name, t.session_id, t.timestamp, t.role "
        "FROM content_fts fts JOIN content_blocks cb ON cb.rowid = fts.rowid "
        "JOIN turns t ON t.id = cb.turn_id WHERE content_fts MATCH ? ORDER BY t.timestamp DESC LIMIT ?",
        (text, limit),
    ).fetchall()
    if not rows:
        print("No results.")
        return
    for block_id, btype, content, tool_name, sid, ts, role in rows:
        label = "[" + (tool_name or btype) + "]"
        snippet = (content or "")[:200].replace("\n", " ").strip()
        print(ts + "  " + sid[:12] + "  " + role.rjust(12) + " " + label)
        print("  " + snippet)
        print()


def cmd_why(db, filepath, limit=20):
    rows = db.execute(
        "SELECT fo.operation, fo.file_path, fo.timestamp, t.session_id, t.turn_index, t.id "
        "FROM file_operations fo JOIN content_blocks cb ON cb.id = fo.block_id "
        "JOIN turns t ON t.id = cb.turn_id WHERE fo.file_path LIKE ? ORDER BY fo.timestamp DESC LIMIT ?",
        ("%" + filepath + "%", limit),
    ).fetchall()
    if not rows:
        print("No file operations for " + repr(filepath) + ". Searching content...")
        cmd_search(db, filepath, limit)
        return
    seen = set()
    for op, fpath, ts, sid, tidx, turn_id in rows:
        if turn_id in seen:
            continue
        seen.add(turn_id)
        print("-- " + ts + "  session:" + sid[:12] + "  turn:" + str(tidx) + "  op:" + op + " --")
        print("   File: " + fpath)
        ctx = db.execute(
            "SELECT cb.block_type, cb.content FROM content_blocks cb "
            "JOIN turns t ON t.id = cb.turn_id WHERE t.session_id = ? "
            "AND t.turn_index BETWEEN ? AND ? AND cb.block_type IN ('thinking', 'text') "
            "ORDER BY t.turn_index, cb.block_index",
            (sid, max(0, tidx - 1), tidx + 1),
        ).fetchall()
        for btype, ctx_content in ctx:
            if ctx_content:
                snippet = ctx_content[:300].replace("\n", " ").strip()
                prefix = "  Thinking" if btype == "thinking" else "  Said"
                print(prefix + ": " + snippet)
        print()


def cmd_commit(db, commit_hash):
    row = db.execute(
        "SELECT hash, session_id, turn_id, message, timestamp, branch, files_changed "
        "FROM git_commits WHERE hash LIKE ?", (commit_hash + "%",),
    ).fetchone()
    if not row:
        print("Commit " + commit_hash + " not found. Run 'ingest' first.")
        return
    chash, sid, turn_id, msg, ts, branch, files_json = row
    files = json.loads(files_json) if files_json else []
    print("Commit:  " + chash[:12])
    print("Time:    " + (ts or "?"))
    print("Branch:  " + (branch or "?"))
    print("Message: " + (msg or ""))
    if files:
        print("Files:   " + ", ".join(files[:10]))
        if len(files) > 10:
            print("         ... and " + str(len(files) - 10) + " more")
    print()
    if sid and turn_id:
        print("-- Session " + sid[:12] + " context --")
        turn_row = db.execute("SELECT turn_index FROM turns WHERE id = ?", (turn_id,)).fetchone()
        if turn_row:
            tidx = turn_row[0]
            ctx = db.execute(
                "SELECT t.turn_index, t.role, cb.block_type, cb.content, cb.tool_name "
                "FROM turns t JOIN content_blocks cb ON cb.turn_id = t.id "
                "WHERE t.session_id = ? AND t.turn_index BETWEEN ? AND ? "
                "ORDER BY t.turn_index, cb.block_index",
                (sid, max(0, tidx - 3), tidx + 1),
            ).fetchall()
            for tidx2, role, btype, ctx_content, tname in ctx:
                if ctx_content:
                    snippet = ctx_content[:300].replace("\n", " ").strip()
                    label = tname or btype
                    print("  [" + str(tidx2) + "] " + role + " (" + label + "): " + snippet)
        print()
    else:
        print("  (No session correlation)")


def cmd_sessions(db):
    rows = db.execute(
        "SELECT s.id, s.project_path, s.start_time, s.branch, s.model, "
        "COUNT(DISTINCT t.id), COUNT(DISTINCT CASE WHEN cb.block_type = 'tool_use' THEN cb.id END) "
        "FROM sessions s LEFT JOIN turns t ON t.session_id = s.id "
        "LEFT JOIN content_blocks cb ON cb.turn_id = t.id GROUP BY s.id ORDER BY s.start_time DESC",
    ).fetchall()
    if not rows:
        print("No sessions.")
        return
    for sid, proj, start, branch, model, turns, tools in rows:
        print(sid[:12] + "  " + (start or "?").ljust(25) + "  " + str(turns).rjust(3) + " turns  "
              + str(tools).rjust(3) + " tools  " + (branch or "").ljust(30) + "  " + (model or ""))


def cmd_replay(db, session_id):
    row = db.execute(
        "SELECT id, project_path, start_time, branch, model FROM sessions WHERE id LIKE ?",
        (session_id + "%",),
    ).fetchone()
    if not row:
        print("Session " + session_id + " not found.")
        return
    sid, proj, start, branch, model = row
    print("Session: " + sid)
    print("Project: " + (proj or "?"))
    print("Started: " + (start or "?"))
    print("Branch:  " + (branch or "?"))
    print("Model:   " + (model or "?"))
    print("=" * 72)
    turns = db.execute(
        "SELECT t.turn_index, t.role, t.timestamp, cb.block_type, cb.content, cb.tool_name, cb.tool_input "
        "FROM turns t JOIN content_blocks cb ON cb.turn_id = t.id "
        "WHERE t.session_id = ? ORDER BY t.turn_index, cb.block_index", (sid,),
    ).fetchall()
    current_turn = -1
    for tidx, role, ts, btype, content, tname, tinput in turns:
        if tidx != current_turn:
            current_turn = tidx
            print("\n-- Turn " + str(tidx) + " (" + role + ") " + (ts or "") + " --")
        if btype == "thinking":
            snippet = (content or "")[:500]
            if len(content or "") > 500:
                snippet += "..."
            print("  [thinking] " + snippet)
        elif btype == "text":
            print("  " + (content or ""))
        elif btype == "tool_use":
            preview = ""
            if tinput:
                try:
                    parsed = json.loads(tinput)
                    if "command" in parsed:
                        preview = parsed["command"][:120]
                    elif "file_path" in parsed:
                        preview = parsed["file_path"]
                    elif "pattern" in parsed:
                        preview = "pattern: " + parsed["pattern"]
                    else:
                        preview = tinput[:120]
                except Exception:
                    preview = (tinput or "")[:120]
            print("  [" + (tname or "?") + "] " + preview)
        elif btype == "tool_result":
            snippet = (content or "")[:200].replace("\n", " ")
            print("  [result] " + snippet)


def cmd_files(db, session_id=None, limit=30):
    if session_id:
        rows = db.execute(
            "SELECT operation, file_path, timestamp, session_id FROM file_operations "
            "WHERE session_id LIKE ? ORDER BY timestamp DESC LIMIT ?",
            (session_id + "%", limit),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT operation, file_path, timestamp, session_id FROM file_operations "
            "ORDER BY timestamp DESC LIMIT ?", (limit,),
        ).fetchall()
    if not rows:
        print("No file operations.")
        return
    for op, fpath, ts, sid in rows:
        print((ts or "?") + "  " + op.ljust(10) + "  " + sid[:8] + "  " + fpath)


def cmd_tools(db, tool_name=None, limit=20):
    if tool_name:
        rows = db.execute(
            "SELECT cb.tool_name, cb.tool_input, t.timestamp, t.session_id "
            "FROM content_blocks cb JOIN turns t ON t.id = cb.turn_id "
            "WHERE cb.block_type = 'tool_use' AND cb.tool_name LIKE ? ORDER BY t.timestamp DESC LIMIT ?",
            ("%" + tool_name + "%", limit),
        ).fetchall()
        if not rows:
            print("No calls to " + repr(tool_name) + ".")
            return
        for tname, tinput, ts, sid in rows:
            preview = ""
            if tinput:
                try:
                    parsed = json.loads(tinput)
                    preview = str(parsed.get("command", parsed.get("file_path", tinput[:100])))[:100]
                except Exception:
                    preview = (tinput or "")[:100]
            print((ts or "?") + "  " + sid[:8] + "  " + (tname or "").ljust(15) + "  " + preview)
    else:
        rows = db.execute(
            "SELECT tool_name, COUNT(*) FROM content_blocks "
            "WHERE block_type = 'tool_use' AND tool_name IS NOT NULL GROUP BY tool_name ORDER BY COUNT(*) DESC",
        ).fetchall()
        if rows:
            print("Tool usage summary:")
            for name, cnt in rows:
                print("  " + str(cnt).rjust(5) + "  " + name)
        else:
            print("No tool calls.")


def cmd_stats(db):
    print("Database statistics:")
    for table in ["sessions", "turns", "content_blocks", "file_operations", "git_commits"]:
        cnt = db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]
        print("  " + table.ljust(20) + "  " + "{:,}".format(cnt))
    db_path = db.execute("PRAGMA database_list").fetchone()[2]
    if db_path and os.path.exists(db_path):
        size = os.path.getsize(db_path)
        print("\n  Database size: " + "{:.1f}".format(size / 1024) + " KB")


def main():
    parser = argparse.ArgumentParser(description="session-history: searchable database of Claude Code conversation logs")
    parser.add_argument("--db", default=DEFAULT_DB, help="Database path")
    parser.add_argument("--logs", default=DEFAULT_LOGS, help="JSONL logs directory")
    parser.add_argument("-q", "--quiet", action="store_true", help="Suppress progress output")
    sub = parser.add_subparsers(dest="command")
    p = sub.add_parser("ingest", help="Ingest conversation logs")
    p.add_argument("--repo", default=".", help="Git repo for commit correlation")
    p = sub.add_parser("search", help="Full-text search")
    p.add_argument("text")
    p.add_argument("-n", "--limit", type=int, default=20)
    p = sub.add_parser("why", help="Find context around a file")
    p.add_argument("file")
    p.add_argument("-n", "--limit", type=int, default=20)
    p = sub.add_parser("commit", help="Context around a commit")
    p.add_argument("hash")
    sub.add_parser("sessions", help="List sessions")
    p = sub.add_parser("replay", help="Replay a session")
    p.add_argument("session_id")
    p = sub.add_parser("files", help="List file operations")
    p.add_argument("session_id", nargs="?")
    p.add_argument("-n", "--limit", type=int, default=30)
    p = sub.add_parser("tools", help="Tool usage")
    p.add_argument("name", nargs="?")
    p.add_argument("-n", "--limit", type=int, default=20)
    sub.add_parser("stats", help="Database statistics")
    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return
    db = init_db(args.db)
    try:
        if args.command == "ingest":
            if not args.quiet:
                print("Ingesting conversation logs...", file=sys.stderr)
            n = ingest_all(db, args.logs, args.quiet)
            if not args.quiet:
                print("Ingested " + str(n) + " new events.", file=sys.stderr)
                print("Correlating git commits...", file=sys.stderr)
            c = correlate_commits(db, args.repo)
            if not args.quiet:
                print("Found " + str(c) + " new commits.", file=sys.stderr)
        elif args.command == "search":
            cmd_search(db, args.text, args.limit)
        elif args.command == "why":
            cmd_why(db, args.file, args.limit)
        elif args.command == "commit":
            cmd_commit(db, args.hash)
        elif args.command == "sessions":
            cmd_sessions(db)
        elif args.command == "replay":
            cmd_replay(db, args.session_id)
        elif args.command == "files":
            cmd_files(db, args.session_id, args.limit)
        elif args.command == "tools":
            cmd_tools(db, args.name, args.limit)
        elif args.command == "stats":
            cmd_stats(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
