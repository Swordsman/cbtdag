#!/usr/bin/env python3
"""Parallel file scheduler for taskdagger v1.1 DAGs with files[]."""

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set


class Scheduler:
    def __init__(self, dag: Dict[str, Any], state: Optional[Dict[str, Any]] = None):
        self.dag = dag
        self.files_by_id = {f["id"]: f for f in dag.get("files", [])}
        self.state = state or self._init_state()

    def _init_state(self) -> Dict[str, Any]:
        files_state = {}
        for f in self.dag.get("files", []):
            files_state[f["id"]] = {
                "status": "pending",
                "worker_pid": None,
                "stub_hash": None,
                "output_hash": None,
                "started_at": None,
                "completed_at": None,
                "error": None,
            }
        return {
            "files": files_state,
            "completed": 0,
            "failed": 0,
            "blocked": 0,
            "total": len(files_state),
            "current_parallel": 1,
        }

    def get_ready_files(self) -> List[str]:
        ready = []
        for file_id, fstate in self.state["files"].items():
            if fstate["status"] != "pending":
                continue
            fdef = self.files_by_id[file_id]
            imports = fdef.get("imports", [])
            if all(
                self.state["files"].get(imp["file_id"], {}).get("status") == "complete"
                for imp in imports
            ):
                ready.append(file_id)
        return ready

    def place_stubs(self, output_dir: Path) -> None:
        for file_id, fdef in self.files_by_id.items():
            stub = fdef.get("stub", "")
            if not stub:
                continue
            file_path = output_dir / fdef["path"]
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(stub)
            self.state["files"][file_id]["stub_hash"] = self._hash_string(stub)

    def on_worker_complete(self, file_id: str, file_path: str) -> None:
        fstate = self.state["files"].get(file_id)
        if not fstate:
            raise ValueError(f"Unknown file: {file_id}")

        new_hash = self._hash_file(file_path)
        stub_hash = fstate.get("stub_hash")

        if stub_hash and new_hash == stub_hash:
            fstate["status"] = "failed"
            fstate["error"] = "worker produced unchanged stub"
            fstate["completed_at"] = time.time()
            self.state["failed"] += 1
            self._propagate_blocked(file_id)
            raise ValueError(f"File {file_id} unchanged from stub")

        fstate["output_hash"] = new_hash
        fstate["status"] = "complete"
        fstate["completed_at"] = time.time()
        fstate["worker_pid"] = None
        self.state["completed"] += 1

    def mark_failed(self, file_id: str, error: str) -> None:
        fstate = self.state["files"][file_id]
        fstate["status"] = "failed"
        fstate["error"] = error
        fstate["completed_at"] = time.time()
        fstate["worker_pid"] = None
        self.state["failed"] += 1
        self._propagate_blocked(file_id)

    def _propagate_blocked(self, failed_file_id: str) -> None:
        fdef = self.files_by_id[failed_file_id]
        for consumer_id in fdef.get("consumers", []):
            cstate = self.state["files"].get(consumer_id)
            if cstate and cstate["status"] == "pending":
                cstate["status"] = "blocked"
                cstate["error"] = f"dependency {failed_file_id} failed"
                self.state["blocked"] += 1
                self._propagate_blocked(consumer_id)

    def is_done(self) -> bool:
        return all(
            s["status"] in ("complete", "failed", "blocked")
            for s in self.state["files"].values()
        )

    def _hash_file(self, path: str) -> str:
        sha = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(65536), b""):
                sha.update(block)
        return sha.hexdigest()

    def _hash_string(self, s: str) -> str:
        return hashlib.sha256(s.encode()).hexdigest()

    def save_state(self, path: Path) -> None:
        path.write_text(json.dumps(self.state, indent=2))

    @classmethod
    def load_state(cls, path: Path) -> Dict[str, Any]:
        return json.loads(path.read_text())

    def generate_brief(self, file_id: str, output_dir: Path) -> str:
        fdef = self.files_by_id[file_id]
        lines = [
            f"# File: {fdef['path']}",
            f"Language: {fdef.get('language', 'unknown')}",
            "",
            "## Exports",
        ]
        for exp in fdef.get("exports", []):
            sig = exp.get("signature", exp["name"])
            lines.append(f"- `{sig}`")
        lines.append("")

        imports = fdef.get("imports", [])
        if imports:
            lines.append("## Import Stubs")
            lines.append("")
            for imp in imports:
                imp_fdef = self.files_by_id.get(imp["file_id"])
                if not imp_fdef:
                    continue
                imp_path = output_dir / imp_fdef["path"]
                lines.append(f"### {imp_fdef['path']}")
                if imp_path.exists():
                    lines.append("```")
                    lines.append(imp_path.read_text())
                    lines.append("```")
                else:
                    lines.append("(not yet available)")
                lines.append("")

        return "\n".join(lines)


def _log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


class AlertPipe:
    """Write structured alert events to a named FIFO for external watchers."""

    def __init__(self, pipe_path: Path):
        self.path = pipe_path
        if pipe_path.exists():
            pipe_path.unlink()
        os.mkfifo(str(pipe_path))
        self._fd = None

    def _ensure_open(self):
        if self._fd is None:
            self._fd = os.open(str(self.path), os.O_WRONLY | os.O_NONBLOCK)

    def send(self, event: str, file_id: str = "", detail: str = ""):
        line = json.dumps({"t": time.time(), "event": event, "file": file_id, "detail": detail}) + "\n"
        try:
            self._ensure_open()
            os.write(self._fd, line.encode())
        except (OSError, BrokenPipeError):
            if self._fd is not None:
                try:
                    os.close(self._fd)
                except OSError:
                    pass
                self._fd = None

    def close(self):
        if self._fd is not None:
            try:
                os.close(self._fd)
            except OSError:
                pass
        try:
            self.path.unlink(missing_ok=True)
        except OSError:
            pass


def _worker_runtime(fstate: Dict) -> Optional[float]:
    if fstate.get("started_at"):
        return time.time() - fstate["started_at"]
    return None


def _format_duration(seconds: float) -> str:
    if seconds < 60:
        return f"{seconds:.0f}s"
    return f"{seconds / 60:.1f}m"


# Distress patterns derived from empirical comparison of struggling vs successful
# ds-flash sessions. Patterns with ratios below 3x in real data were dropped.
# Tuples of (compiled regex, weight). Score = sum of weights * match count.
DISTRESS_PATTERNS = [
    # Pivoting (9-19x overrepresented in struggling sessions)
    (re.compile(r"\blet me try\b", re.I), 2),
    (re.compile(r"\btry a different\b", re.I), 3),
    (re.compile(r"\bdifferent approach\b", re.I), 3),
    (re.compile(r"\bcompletely different\b", re.I), 4),
    # Retreat to simpler scope (10-24x)
    (re.compile(r"\bminimal\b", re.I), 2),
    (re.compile(r"\bbasic\b", re.I), 1),
    (re.compile(r"\bsimplif", re.I), 2),
    (re.compile(r"\bwithout\b", re.I), 1),
    # Infrastructure distress (15-287x)
    (re.compile(r"\btimeout\b", re.I), 3),
    (re.compile(r"\binfinite\b", re.I), 3),
    (re.compile(r"\bhang(?:ing|s)?\b", re.I), 2),
    (re.compile(r"\bstuck\b", re.I), 4),
    # Self-doubt / complexity admission
    (re.compile(r"\bconfused\b", re.I), 3),
    (re.compile(r"\bthe problem is\b", re.I), 1),
    (re.compile(r"\bisn't working\b", re.I), 3),
    (re.compile(r"\bnot working\b", re.I), 3),
    (re.compile(r"\bgetting complicated\b", re.I), 4),
    (re.compile(r"\bimpossible\b", re.I), 4),
    (re.compile(r"\bgive up\b", re.I), 5),
    (re.compile(r"\bsimpler approach\b", re.I), 3),
    (re.compile(r"\btruncated\b", re.I), 2),
    (re.compile(r"\bis strange\b", re.I), 2),
    (re.compile(r"\bis complex\b", re.I), 2),
    (re.compile(r"\bhas issues\b", re.I), 2),
    # Tracebacks in output (not model-verbal, but a direct signal)
    (re.compile(r"Traceback \(most recent call last\)"), 5),
    # Punctuation: "..." trailing off = hedging/confusion
    (re.compile(r"\.\.\.\s*$", re.M), 1),
    (re.compile(r"\.\.\.\n", re.M), 1),
]

# Anti-distress: positive progress signals that subtract from score
PROGRESS_PATTERNS = [
    (re.compile(r"!", re.M), 1),
    (re.compile(r"\bexcellent\b", re.I), 2),
    (re.compile(r"\bI found the issue\b", re.I), 3),
    (re.compile(r"\bfixed\b", re.I), 1),
    (re.compile(r"\bworks\b", re.I), 1),
    (re.compile(r"\bsuccessfully\b", re.I), 2),
    (re.compile(r"\bdone\b", re.I), 1),
    (re.compile(r"\bcorrect\b", re.I), 1),
]

DISTRESS_THRESHOLD = 6


def check_distress(output_path: Path, tail_bytes: int = 8192) -> tuple[int, list[str]]:
    """Read tail of worker output file and score for distress patterns.
    Returns (score, list of matched pattern snippets)."""
    if not output_path.exists():
        return 0, []
    try:
        size = output_path.stat().st_size
        with open(output_path) as f:
            if size > tail_bytes:
                f.seek(size - tail_bytes)
                f.readline()
            text = f.read()
    except (OSError, UnicodeDecodeError):
        return 0, []

    score = 0
    matches = []
    for pattern, weight in DISTRESS_PATTERNS:
        hits = pattern.findall(text)
        if hits:
            score += weight * len(hits)
            matches.append(f"{hits[0]}(x{len(hits)})" if len(hits) > 1 else hits[0])
    for pattern, weight in PROGRESS_PATTERNS:
        hits = pattern.findall(text)
        if hits:
            score -= weight * len(hits)
    return max(0, score), matches


def _ask_worker_if_thinking(
    session_path: Path, model: str, out_dir: Path, file_id: str,
) -> bool:
    """Clone a stalled worker's session and ask if it was doing something hard."""
    import shutil
    import tempfile
    clone_dir = Path(tempfile.mkdtemp(prefix=f"stall-check-{file_id}-"))
    clone_session = clone_dir / "session.jsonl"
    shutil.copy2(session_path, clone_session)

    probe_out = clone_dir / "answer.out"
    try:
        result = subprocess.run(
            [
                "ds",
                "--session", str(clone_session),
                "-m", model,
                "--persist", "off",
                "--max-turns", "1",
                "--out", str(probe_out),
                "You've been idle for over 6 minutes. Were you in the middle of "
                "something that requires really deep thinking — like a complex "
                "algorithm, a tricky concurrency problem, or a large design decision? "
                "Answer only YES or NO.",
            ],
            timeout=30,
            capture_output=True,
        )
        if probe_out.exists():
            answer = probe_out.read_text().strip().lower()
            return "yes" in answer
    except (subprocess.TimeoutExpired, OSError) as e:
        _log(f"STALL CHECK: probe failed for {file_id}: {e}")
    finally:
        shutil.rmtree(clone_dir, ignore_errors=True)
    return False


def _kill_all(active_workers: Dict[str, subprocess.Popen]) -> None:
    for fid, proc in active_workers.items():
        proc.terminate()
    for fid, proc in active_workers.items():
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def _find_lockbox_server() -> str:
    """Locate lockbox-server, preferring PATH then known locations."""
    import shutil
    found = shutil.which("lockbox-server")
    if found:
        return found
    candidates = [
        Path(__file__).parent.parent / "ds-worker" / "lockbox-server",
        Path.home() / "code-combo-home" / "ds-worker" / "lockbox-server",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    raise FileNotFoundError("lockbox-server not found on PATH or in ds-worker/")


def run_scheduler(
    dag_path: Path,
    trunk_path: Path,
    output_dir: Path,
    max_parallel: int = 64,
    model: str = "flash",
    dry_run: bool = False,
    allow_net: bool = False,
    worker_timeout: float = 600,
    heartbeat_interval: float = 30,
) -> int:
    dag = json.loads(dag_path.read_text())

    if not dag.get("files"):
        _log("ERROR: DAG has no files[] section. Need taskdagger v1.1 with file-first contracts.")
        return 1

    state_path = output_dir / ".scheduler-state.json"
    sessions_dir = output_dir / ".sessions"
    briefs_dir = output_dir / ".briefs"
    out_dir = output_dir / ".output"

    for d in [sessions_dir, briefs_dir, out_dir]:
        d.mkdir(parents=True, exist_ok=True)

    if state_path.exists():
        state = Scheduler.load_state(state_path)
        sched = Scheduler(dag, state)
        reset_count = 0
        for fid, fstate in sched.state["files"].items():
            if fstate["status"] in ("building", "failed", "blocked"):
                fstate["status"] = "pending"
                fstate["worker_pid"] = None
                fstate["error"] = None
                reset_count += 1
                old_session = sessions_dir / f"{fid}.jsonl"
                if old_session.exists():
                    old_session.unlink()
        sched.state["failed"] = 0
        sched.state["blocked"] = 0
        _log(f"Resumed from state: {sched.state['completed']}/{sched.state['total']} complete, {reset_count} reset to pending")
    else:
        sched = Scheduler(dag)
        sched.place_stubs(output_dir)
        sched.save_state(state_path)
        _log(f"Initialized {sched.state['total']} files, stubs placed")

    if dry_run:
        ready = sched.get_ready_files()
        _log(f"Dry run: {len(ready)} files ready to build:")
        for fid in ready:
            fdef = sched.files_by_id[fid]
            _log(f"  {fid} -> {fdef['path']}")
        return 0

    lockbox_server = _find_lockbox_server()
    _log(f"Lockbox server: {lockbox_server}")

    mcp_config_path = output_dir / ".mcp-config.json"
    mcp_config_path.write_text('{"guard": {"default": "allow"}}')
    _log(f"MCP config: guard=allow")

    alert_pipe_path = output_dir / ".alerts"
    alert = None
    try:
        alert = AlertPipe(alert_pipe_path)
        _log(f"Alert pipe: {alert_pipe_path}")
    except OSError as e:
        _log(f"Alert pipe unavailable ({e}), running without alerts")

    current_parallel = max_parallel
    sched.state["current_parallel"] = current_parallel
    active_workers: Dict[str, subprocess.Popen] = {}
    stall_checked: Set[str] = set()
    last_heartbeat = time.time()

    _log(f"Concurrency: {current_parallel}")
    _log(f"Worker timeout: {_format_duration(worker_timeout)}, heartbeat every {_format_duration(heartbeat_interval)}")

    while not sched.is_done():
        now = time.time()
        completed_ids = []
        timed_out_ids = []

        for fid, proc in active_workers.items():
            ret = proc.poll()
            if ret is not None:
                completed_ids.append(fid)
                fdef = sched.files_by_id[fid]
                file_path = str(output_dir / fdef["path"])
                usage_file = out_dir / f"{fid}.usage"
                turns = sum(1 for _ in open(usage_file)) if usage_file.exists() else 0
                if ret == 0 and os.path.exists(file_path):
                    try:
                        sched.on_worker_complete(fid, file_path)
                        rt = _worker_runtime(sched.state["files"][fid])
                        _log(f"COMPLETE: {fid} ({fdef['path']}) [{_format_duration(rt)}, {turns}t]")
                        if alert:
                            alert.send("complete", fid, f"{fdef['path']} {_format_duration(rt)} {turns}t")
                    except ValueError as e:
                        sched.mark_failed(fid, str(e))
                        _log(f"FAILED: {fid} - {e} [{turns}t]")
                        if alert:
                            alert.send("failed", fid, str(e))
                else:
                    if turns == 0 and sched.state["files"][fid].get("retries", 0) < 3:
                        sched.state["files"][fid]["retries"] = sched.state["files"][fid].get("retries", 0) + 1
                        sched.state["files"][fid]["status"] = "pending"
                        sched.state["files"][fid]["worker_pid"] = None
                        old_session = sessions_dir / f"{fid}.jsonl"
                        if old_session.exists():
                            old_session.unlink()
                        _log(f"RETRY: {fid} - exit code {ret}, 0 turns (infra failure), attempt {sched.state['files'][fid]['retries']}")
                        if alert:
                            alert.send("retry", fid, f"exit {ret} 0t")
                    else:
                        sched.mark_failed(fid, f"worker exited {ret}")
                        _log(f"FAILED: {fid} - exit code {ret} [{turns}t]")
                        if alert:
                            alert.send("failed", fid, f"exit {ret}")
                sched.save_state(state_path)
            else:
                # Idle-based tiered timeout:
                # >10min idle: always kill (hard ceiling)
                # >6min idle: kill unless file looks complex (many exports/imports)
                # >3min idle: warn only (in heartbeat)
                last_active = 0
                for suffix in [".out", ".think", ".usage"]:
                    probe = out_dir / f"{fid}{suffix}"
                    if probe.exists():
                        last_active = max(last_active, probe.stat().st_mtime)
                idle = (now - last_active) if last_active else 0

                if idle > 600:
                    timed_out_ids.append((fid, "idle >10m"))
                elif idle > 360 and fid not in stall_checked:
                    stall_checked.add(fid)
                    _log(f"STALL CHECK: {fid} idle {_format_duration(idle)}, asking worker...")
                    if alert:
                        alert.send("stall", fid, f"idle {_format_duration(idle)}")
                    thinking_hard = _ask_worker_if_thinking(
                        sessions_dir / f"{fid}.jsonl", model, out_dir, fid)
                    if thinking_hard:
                        _log(f"STALL CHECK: {fid} says yes, extending to 10m ceiling")
                    else:
                        timed_out_ids.append((fid, "idle >6m, worker not thinking hard"))

                # Also enforce hard wall-clock cap
                rt = _worker_runtime(sched.state["files"][fid])
                if rt and rt > worker_timeout:
                    timed_out_ids.append((fid, f"wall clock >{_format_duration(worker_timeout)}"))

        for fid, reason in timed_out_ids:
            proc = active_workers[fid]
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
            fdef = sched.files_by_id[fid]
            sched.mark_failed(fid, f"timeout: {reason}")
            _log(f"FAILED: {fid} ({fdef['path']}) — {reason}")
            if alert:
                alert.send("failed", fid, reason)
            sched.save_state(state_path)

        for fid in completed_ids:
            del active_workers[fid]

        if len(active_workers) < current_parallel:
            ready = sched.get_ready_files()
            slots = current_parallel - len(active_workers)
            for fid in ready[:slots]:
                if fid in active_workers:
                    continue
                fdef = sched.files_by_id[fid]
                brief_path = briefs_dir / f"{fid}.md"
                brief_path.write_text(sched.generate_brief(fid, output_dir))

                lockbox_log = out_dir / f"{fid}.lockbox.jsonl"
                cmd = [
                    "ds",
                    "--session", str(sessions_dir / f"{fid}.jsonl"),
                    "--mcp", f"{lockbox_server} {output_dir} --log {lockbox_log}{' --allow-net' if allow_net else ''}",
                    "--mcp-config", str(mcp_config_path),
                    "--context", str(trunk_path),
                    "--context", str(brief_path),
                    "-m", model,
                    "--persist", "off",
                    "--max-turns", "200",
                    "--out", str(out_dir / f"{fid}.out"),
                    "--think-out", str(out_dir / f"{fid}.think"),
                    "--usage-out", str(out_dir / f"{fid}.usage"),
                    f"Implement {fdef['path']} according to the contract. "
                    f"Write the file to {fdef['path']} using your write_file tool. "
                    f"For large files, build incrementally: write a skeleton with "
                    f"stubs first, verify it loads/compiles, then fill in each "
                    f"function one at a time using edit_file. Do not try to write "
                    f"the entire file in one shot.",
                ]

                sched.state["files"][fid]["status"] = "building"
                sched.state["files"][fid]["started_at"] = time.time()
                proc = subprocess.Popen(cmd)
                sched.state["files"][fid]["worker_pid"] = proc.pid
                active_workers[fid] = proc
                sched.save_state(state_path)
                _log(f"SPAWNED: {fid} ({fdef['path']}) pid={proc.pid}")
                if alert:
                    alert.send("spawn", fid, fdef['path'])

        # Periodic heartbeat
        if active_workers and now - last_heartbeat >= heartbeat_interval:
            last_heartbeat = now
            c, f, b = sched.state["completed"], sched.state["failed"], sched.state["blocked"]
            total = sched.state["total"]
            pct = (c / total * 100) if total else 0
            _log(f"HEARTBEAT: {c}/{total} done ({pct:.0f}%) "
                 f"failed={f} blocked={b} active={len(active_workers)} "
                 f"concurrency={current_parallel}")
            for fid in active_workers:
                rt = _worker_runtime(sched.state["files"][fid])
                rt_str = _format_duration(rt) if rt else "?"
                usage_file = out_dir / f"{fid}.usage"
                turns = 0
                if usage_file.exists():
                    turns = sum(1 for _ in open(usage_file))

                # Liveness: time since last token from worker
                # ds writes --out continuously, so its mtime = last output
                last_active = 0
                for suffix in [".out", ".think", ".usage"]:
                    probe = out_dir / f"{fid}{suffix}"
                    if probe.exists():
                        last_active = max(last_active, probe.stat().st_mtime)
                if last_active:
                    idle = now - last_active
                    idle_str = _format_duration(idle)
                else:
                    idle = 0
                    idle_str = "new"

                warnings = []
                if turns > 20:
                    warnings.append("HIGH TURNS")
                if idle > 360:
                    warnings.append(f"STALLED {idle_str}")
                elif idle > 180:
                    warnings.append(f"IDLE {idle_str}")
                dscore, dmatches = check_distress(out_dir / f"{fid}.out")
                if dscore >= DISTRESS_THRESHOLD:
                    warnings.append(f"DISTRESS({dscore}): {', '.join(dmatches)}")
                    if alert:
                        alert.send("distress", fid, f"score={dscore}")
                warn = (" ⚠ " + " | ".join(warnings)) if warnings else ""
                _log(f"  worker: {fid} t={turns} up={rt_str} idle={idle_str}{warn}")

        if active_workers:
            time.sleep(2)
        elif not sched.get_ready_files():
            break

    _log("")
    _log(f"=== BUILD COMPLETE ===")
    if alert:
        alert.send("done", "", f"completed={sched.state['completed']} failed={sched.state['failed']}")
        alert.close()
    _log(f"Completed: {sched.state['completed']}/{sched.state['total']}")
    _log(f"Failed:    {sched.state['failed']}")
    _log(f"Blocked:   {sched.state['blocked']}")
    _log(f"Final concurrency: {current_parallel}")

    if sched.state["failed"] > 0:
        _log("")
        _log("Failed files:")
        for fid, fstate in sched.state["files"].items():
            if fstate["status"] in ("failed", "blocked"):
                _log(f"  {fid}: {fstate['error']}")

    if alert:
        alert.close()
    return 1 if sched.state["failed"] > 0 else 0


def main():
    parser = argparse.ArgumentParser(description="Parallel file scheduler for taskdagger v1.1")
    parser.add_argument("dag", type=Path, help="Path to taskdagger JSON with files[]")
    parser.add_argument("trunk", type=Path, help="Path to trunk context (mimepack)")
    parser.add_argument("output_dir", type=Path, help="Output directory for built files")
    parser.add_argument("--max-parallel", type=int, default=64, help="concurrency ceiling")
    parser.add_argument("--model", default="flash")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--allow-net", action="store_true", help="allow network access in lockbox sandbox")
    parser.add_argument("--timeout", type=float, default=600, help="per-worker timeout in seconds (default 600)")
    parser.add_argument("--heartbeat", type=float, default=30, help="heartbeat interval in seconds (default 30)")
    args = parser.parse_args()
    sys.exit(run_scheduler(
        args.dag, args.trunk, args.output_dir,
        args.max_parallel, args.model, args.dry_run,
        allow_net=args.allow_net,
        worker_timeout=args.timeout,
        heartbeat_interval=args.heartbeat,
    ))


if __name__ == "__main__":
    main()
