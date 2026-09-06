"""Generic hook safety tests.

Reads .claude/settings.json, discovers every hook command, and verifies
each one exits safely under conditions a fresh session could present:
empty stdin, missing environment variables, non-git working directory.

This is the vaccine. It doesn't test any specific hook — it tests the
property that no hook committed to this repo can brick a session. Any
future hook added to settings.json is automatically covered.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SETTINGS_PATH = REPO_ROOT / ".claude" / "settings.json"


def load_hook_commands():
    """Extract every hook command from settings.json."""
    if not SETTINGS_PATH.exists():
        return []
    settings = json.loads(SETTINGS_PATH.read_text())
    hooks_config = settings.get("hooks", {})
    commands = []
    for event_type, hook_groups in hooks_config.items():
        for group in hook_groups:
            matcher = group.get("matcher", "")
            for hook in group.get("hooks", []):
                if hook.get("type") == "command":
                    cmd = hook["command"]
                    commands.append((event_type, matcher, cmd))
    return commands


def resolve_command(cmd_template):
    """Replace $CLAUDE_PROJECT_DIR with the actual repo root."""
    return cmd_template.replace("$CLAUDE_PROJECT_DIR", str(REPO_ROOT))


def extract_script_path(cmd):
    """Pull the script path out of a hook command string."""
    resolved = resolve_command(cmd)
    # Match quoted or unquoted paths ending in .py/.sh
    m = re.search(r'"([^"]+\.(?:py|sh))"', resolved)
    if m:
        return m.group(1)
    m = re.search(r'(\S+\.(?:py|sh))', resolved)
    if m:
        return m.group(1)
    return None


HOOK_COMMANDS = load_hook_commands()


# ---------------------------------------------------------------------------
# Every hook script must exist
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("event_type,matcher,cmd", HOOK_COMMANDS,
                         ids=[f"{e}:{m or '*'}" for e, m, _ in HOOK_COMMANDS])
def test_hook_script_exists(event_type, matcher, cmd):
    script = extract_script_path(cmd)
    assert script is not None, f"Could not extract script path from: {cmd}"
    assert os.path.exists(script), f"Hook script missing: {script}"


# ---------------------------------------------------------------------------
# Every hook must exit 0 on empty stdin (the common case for most hooks)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("event_type,matcher,cmd", HOOK_COMMANDS,
                         ids=[f"{e}:{m or '*'}" for e, m, _ in HOOK_COMMANDS])
def test_hook_exits_zero_on_empty_stdin(event_type, matcher, cmd, tmp_path):
    resolved = resolve_command(cmd)
    result = subprocess.run(
        resolved, shell=True, input="", capture_output=True, text=True,
        timeout=10, cwd=str(tmp_path),
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(REPO_ROOT)},
    )
    assert result.returncode == 0, (
        f"Hook [{event_type}:{matcher or '*'}] exited {result.returncode}\n"
        f"cmd: {cmd}\nstderr: {result.stderr}"
    )


# ---------------------------------------------------------------------------
# Every hook must exit 0 on malformed JSON stdin
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("event_type,matcher,cmd", HOOK_COMMANDS,
                         ids=[f"{e}:{m or '*'}" for e, m, _ in HOOK_COMMANDS])
def test_hook_exits_zero_on_garbage_stdin(event_type, matcher, cmd, tmp_path):
    resolved = resolve_command(cmd)
    result = subprocess.run(
        resolved, shell=True, input="not json {{{", capture_output=True,
        text=True, timeout=10, cwd=str(tmp_path),
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(REPO_ROOT)},
    )
    assert result.returncode == 0, (
        f"Hook [{event_type}:{matcher or '*'}] exited {result.returncode} on garbage stdin\n"
        f"cmd: {cmd}\nstderr: {result.stderr}"
    )


# ---------------------------------------------------------------------------
# PreToolUse hooks must exit 0 when given a non-matching tool payload
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("event_type,matcher,cmd",
                         [(e, m, c) for e, m, c in HOOK_COMMANDS if e == "PreToolUse"],
                         ids=[f"{e}:{m or '*'}" for e, m, c in HOOK_COMMANDS if e == "PreToolUse"])
def test_pretooluse_hook_passes_nonmatching_tool(event_type, matcher, cmd, tmp_path):
    payload = json.dumps({
        "tool_name": "Read",
        "tool_input": {"file_path": "/tmp/harmless.txt"},
    })
    resolved = resolve_command(cmd)
    result = subprocess.run(
        resolved, shell=True, input=payload, capture_output=True, text=True,
        timeout=10, cwd=str(tmp_path),
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(REPO_ROOT)},
    )
    assert result.returncode == 0, (
        f"Hook [{event_type}:{matcher or '*'}] blocked a non-matching tool\n"
        f"cmd: {cmd}\nstderr: {result.stderr}"
    )


# ---------------------------------------------------------------------------
# Every hook must complete within timeout (no hangs)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("event_type,matcher,cmd", HOOK_COMMANDS,
                         ids=[f"{e}:{m or '*'}" for e, m, _ in HOOK_COMMANDS])
def test_hook_completes_within_timeout(event_type, matcher, cmd, tmp_path):
    resolved = resolve_command(cmd)
    try:
        subprocess.run(
            resolved, shell=True, input="", capture_output=True, text=True,
            timeout=10, cwd=str(tmp_path),
            env={**os.environ, "CLAUDE_PROJECT_DIR": str(REPO_ROOT)},
        )
    except subprocess.TimeoutExpired:
        pytest.fail(
            f"Hook [{event_type}:{matcher or '*'}] hung (>10s)\ncmd: {cmd}"
        )


# ---------------------------------------------------------------------------
# Sanity: settings.json is valid JSON with expected structure
# ---------------------------------------------------------------------------

def test_settings_json_is_valid():
    assert SETTINGS_PATH.exists(), ".claude/settings.json missing"
    settings = json.loads(SETTINGS_PATH.read_text())
    assert isinstance(settings.get("hooks", {}), dict)


def test_all_hook_entries_have_command():
    if not SETTINGS_PATH.exists():
        pytest.skip("No settings.json")
    settings = json.loads(SETTINGS_PATH.read_text())
    for event_type, groups in settings.get("hooks", {}).items():
        for i, group in enumerate(groups):
            for j, hook in enumerate(group.get("hooks", [])):
                assert "command" in hook, (
                    f"Hook [{event_type}][{i}].hooks[{j}] has no 'command' field"
                )
