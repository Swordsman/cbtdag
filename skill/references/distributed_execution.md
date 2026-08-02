# Distributed Execution

Load when: any worker jobs will run outside the executor's environment (other machine, platform, harness, or time).

Contracts make this legitimate — a work order is text; it runs anywhere. But the build manager loses ambient awareness of remote workers, so three things must be resolved *before* dispatch, not after something catches fire.

## The three requirements

1. **Completion signaling**: how will the build manager know when remote workers stop working — whether done or sideways?
2. **Deliverable transfer**: how do finished results get from the worker's workspace back to the build manager?
3. **Comm channel** (optional but set up proactively): a way for the build manager to say "workers A, B, C — time out, we need to talk." Rarely needed with black-box workers, but when it's needed, it's needed *now*, and it's far easier established before dispatch than during a fire. Assume the user wants one; they'll say otherwise.

## Environment intake

Ask the user what kind of environment(s) the remote workers will run in. Capabilities vary enormously and shape everything downstream:

| Environment type | Signaling | Transfer | Notes |
|---|---|---|---|
| Browser AI platform | Usually manual (user relays) | Upload/download or copy-paste; see transfer mechanics | Workarounds exist: Chrome debug mode, MCP SuperAssistant |
| Code harness (Claude Code, etc.) | Tools available; practically no issues | Filesystem, git, anything | Easiest case |
| Local GPU / localhost | Scriptable | Filesystem | Add a little glue |
| Cloud/remote GPU | Scriptable | scp/API/object storage | Add glue |
| Android / other | Varies wildly | Varies | Intake carefully |

Network path also matters: localhost, LAN, cloud, Tailscale — when code and filesystem access exist, options include sockets, REST/API, MCP, websockets, ngrok, plain webservers. Pick one. When none exist, the fallback is the user manually copy-pasting — which always works.

## Skill availability and self-containment

Check: is this skill present in the remote environment for the workers? If not, either provide it, or — usually better — rely on the fact that work orders are fully self-contained by design. Before dispatching to a skill-less environment, verify the work orders truly are self-contained: conventions included, write-safety guidance included where applicable, zero references to skill reference files. A worker with nothing but its work order must be able to complete the job.

## Transfer mechanics (upload-restricted platforms)

Many browser platforms restrict upload filetypes. Field intel, as of this writing:

- `.txt` is accepted essentially everywhere uploads exist at all
- `.pdf` usually accepted, occasionally rejected
- `.md` frequently rejected (rename to `.md.txt` — works)
- `.zip` almost always excluded when restrictions exist

When multiple files must move through a restricted gate: pack them into a **MIME multipart container** inside a `.txt` file. Preferred tools: mimepack (`.mimepack.txt`) or aimpack (`.aimpack.txt`) — see the aimpack skill if present. Also fine: Linux `munpack`, Python's stdlib `email` module, or just having an AI hand-write the container (`.mime.txt`). MIME is easy, forgiving, plaintext-readable, and vastly better than zip for AI workflows.

Packing rules:
- **No base64** unless the content is genuinely binary — base64 bloats tokens and increases hallucination risk on decode
- **No compression, ever.** Zlib/zip saves ~2% filesize and costs: unreadable-in-place content, decode steps, early compactions, context rot, lost details, wasted repair time. A few KB saved on a 175KB container buys nothing. Never use it.
- For platforms with **no upload at all**: paste the raw MIME container contents directly into the chat. It works perfectly — the container is just text.

## Future consideration

A companion MCP server for this skill (signaling + transfer + comm channel as tools; "skill as plugin") would collapse most of this file into configuration. Parked for now.
