# Free market check

Does something else already do what conspire does? Surveyed 2026-12-09
(the first survey was 2026-09-30).

- **Syncing memory through git: yes, many times over.** About eleven
  tools keep Claude Code's memory as Markdown in a private git
  repository, one store per project.
- **Keeping the index inside Claude Code's load limit: no.** No tool
  found refuses, warns, or prunes when `MEMORY.md` nears the 200-line /
  25KB limit.
- **Memory sync, config sync, and limit enforcement together: none
  found.**
- **Anthropic's own products do not sync local auto memory**, and the
  cloud memory in Projects does not reach the terminal.

So conspire stays. Its sync half is common; its limits-and-pruning half
has no equivalent found.

## What conspire is for

- Memory is plain Markdown in a private git repo you own. Readable,
  diffable, greppable.
- Synced across machines by git. No machine is special. Commit, pull
  and push run at session start and when the human runs `conspire sync`;
  nothing runs per turn or at session end.
- One store per project, matched across machines by git remote.
  Written on purpose by the assistant, one fact per file.
- The `MEMORY.md` index is generated from each file's frontmatter. A
  commit that would put it over Claude Code's load limit is refused.
  The `memory-prune` skill proposes cuts; you approve each one.
- Carries the assistant config too: instructions, settings, skills,
  output styles, session hooks.
- Python standard library. Nothing runs in the background.

## Anthropic's own

**Local auto memory** is per repository and stays on one machine. From
the [memory docs](https://code.claude.com/docs/en/memory): "Auto memory
is machine-local. [...] Files are not shared across machines or cloud
environments." The Claude Code changelog from September to December
2026 has no entry for syncing memory, `CLAUDE.md`, or settings. Only
skills and plugins sync, one way, from the claude.ai account (2.1.275).

**Projects** (redesigned, beta, announced 2026-09-17;
[docs](https://code.claude.com/docs/en/claude-projects)) are the nearest
official thing: "A project is one ongoing conversation where Claude
coordinates a stream of related work for you."

| | Projects | conspire |
|---|---|---|
| memory format | files with a `MEMORY.md` index | files with a `MEMORY.md` index |
| where it lives | Anthropic's cloud | your private git repo |
| terminal CLI | "not in the terminal CLI, the VS Code extension, or the JetBrains plugin" | yes |
| a session on your own machine | "Starts with the project's instructions, but not with its memory files loaded" | reads and writes the store directly |
| editing | ask Claude to remember or forget; read or delete files in settings | any editor |
| history, export | "Data exports don't include the new version of projects yet." | git |
| continuity | one ongoing conversation, working "from recent messages, recent threads, and project memory rather than its full history" | fresh sessions plus memory files |

A single long conversation in the terminal is the other route to
continuity. It stays on one machine, local transcripts are kept 30 days
by default, and compaction is lossy: "detailed instructions from early
in the conversation may be lost."

**Feature requests**, none with a reply from Anthropic:

| issue | asks for | state |
|---|---|---|
| [#87027](https://github.com/anthropics/claude-code/issues/87027) | account-level sync for user config and auto memory | open since 2026-08-15 |
| [#81391](https://github.com/anthropics/claude-code/issues/81391) | stable project identity and cross-machine sync for auto memory | open since 2026-07-26 |
| [#22648](https://github.com/anthropics/claude-code/issues/22648) | account-level settings sync across devices | open since 2026-02-03 |
| [#56793](https://github.com/anthropics/claude-code/issues/56793) | sync `~/.claude/CLAUDE.md` across a user's machines | closed "not planned" by the inactivity bot, 2026-06-03 |

If account-level sync ships for the terminal, the sync half of every
tool below, conspire included, becomes redundant. The limits and
pruning half does not.

## Git-sync tools

All keep Claude Code memory as Markdown in a git repository the user
owns, with one store per project. Sizes are as of 2026-12-09.

| | how memory reaches the repo | same project on two machines | who commits | config too | index limit, pruning | size |
|---|---|---|---|---|---|---|
| **conspire** | `autoMemoryDirectory` | git remote | session-start hook, and you with `conspire sync` | instructions, settings, skills, output styles | index generated; commit refused over the limit; prune skill | small, in daily use |
| [samepage](https://github.com/kuldeep-jadeja/samepage) | `autoMemoryDirectory` | git remote | hooks: session start and end, every 15 minutes | `CLAUDE.md`, shared settings, skills | limit not mentioned; index rebuilt after each merge | 1 commit, 2026-11-28 |
| [memsaga](https://github.com/grimmerk/memsaga) | copies; Claude Code's own files stay in place | same path relative to home | hooks: commit each turn, push at session end | `CLAUDE.md`, skills, hooks, output styles; settings opt-in | limit described, nothing done | 317 commits, 25 stars, 4 releases, one author |
| [ai-memories](https://github.com/darka-io/ai-memories) | symlink | git remote | hooks: commit and push each turn | global `CLAUDE.md`, hooks | limit described, nothing done | 3 commits |
| [claude-memory-sync](https://github.com/turbyho/claude-memory-sync) (turbyho) | symlink | git remote | hooks: commit and push each reply | none | Claude splits a long index into subdirectories; offers a review every 14 days | 27 commits |
| [claude-memory-sync](https://github.com/tahabozdemir/claude-memory-sync) (tahabozdemir) | `autoMemoryDirectory` | git remote | hooks: commit and push each turn | none | not stated | 6 commits |
| [claude-onesync](https://github.com/Jcxu97/claude-onesync) | copies, newer wins | folder name | session start, every 20 minutes | `CLAUDE.md`, settings, skills, hooks, output styles | removes index lines for deleted files | 3 commits; PowerShell, Windows |
| [claude-code-sync](https://github.com/perfectra1n/claude-code-sync) | copies; mainly conversation transcripts | path map per machine | you, or cron | `CLAUDE.md`, settings, skills | none for memory | 174 commits, 104 stars |
| [claude-brain](https://github.com/toroleapinc/claude-brain) | not stated | not stated | hooks: session start and end | `CLAUDE.md`, settings, skills | deduplicates by sending memory to `claude -p` | 38 commits, 97 stars, last push 2026-06-09 |

What separates conspire from the rest of this table:

- **When git runs.** Most others commit from hooks at every turn or at
  session end. conspire syncs at session start and when the human runs
  `conspire sync`, so a session's last writes wait for one of those.
- **The load limit.** memsaga and ai-memories describe it and do
  nothing. turbyho's claude-memory-sync has Claude split the index into
  subdirectory indexes, which Claude Code does not load at session
  start. conspire refuses the commit.
- **The index.** conspire and samepage generate it; the others leave it
  to Claude or to a git merge.

Closest in design is samepage: the same `autoMemoryDirectory`
redirection, the same git-remote matching, a rebuilt index. It is one
commit. Most developed is memsaga, which differs on project matching,
on copying rather than redirecting, and on committing without the
human.

## Memory engines

A different kind of tool: a store with its own search, usually behind
a server, shared by several assistants. None is built around Claude
Code's own memory files.

| | storage | cross-machine sync | who writes | old memories | must run | size |
|---|---|---|---|---|---|---|
| [agentcairn](https://github.com/ccf/agentcairn) | Markdown vault plus a DuckDB cache | "synced vault"; mechanism not named | transcript sweep, and the assistant on purpose | superseded and expired facts are "demoted rather than hidden" | nothing required | 80 stars, 586 commits, beta |
| [rill](https://github.com/rillmd/rill) | Markdown; "Your vault is a Git repository." | `rill push` to a private remote | you and Claude Code skills | not stated | nothing; the Mac app is optional | 9 stars, 187 commits, v0.1 preview |
| [memmy-agent](https://github.com/MemTensor/memmy-agent) | a "local memory database"; format not stated | not stated | automatic from conversations, plus a manual add | manual delete | two systemd user services, two local ports | 2,383 stars, 3,178 commits |
| [mcp-memory](https://github.com/fellowgeek/mcp-memory) | Markdown in the project's `memory/` plus a SQLite index | not stated | the assistant, by tool call | `memory_delete`; a `stale_after` field no stated code acts on | an MCP server the client starts | 226 stars, 16 commits |
| [memloom](https://github.com/memloom/memloom) | embedded Postgres | not stated | the assistant, plus transcript distillation | contradictions: "keeps both and asks" | a daemon and a local port | 16 stars, 313 commits |
| [AliceMemory](https://github.com/samrusani/AliceMemory) | "one SQLite file on your machine" | not stated | the assistant, by tool call | not stated | an MCP server | 6 stars, 2,900 commits, "public alpha, one maintainer" |
| [agentic-memory](https://github.com/agentralabs/agentic-memory) | one binary file, `~/.brain.amem` | copy the file | the assistant, plus automatic capture | "Corrections don't delete -- they SUPERSEDE."; dry-run consolidation | an MCP server | 37 stars, 163 commits, last push 2026-10-02 |

rill is the one engine that syncs through git, but it is a single
vault of personal notes, not one store per project.

The widely used ones, briefly:

- claude-mem (122k stars): SQLite plus Chroma and a local worker
  service; sync is an opt-in cloud.
- basic-memory (4.9k stars): Markdown plus a SQLite index behind an MCP
  server; cross-device sync is a paid cloud plan.
- mem0 (70k stars): needs an LLM and a vector store.
- Letta MemFS: Markdown in git, but per Letta agent and pushed to a
  Letta-hosted remote.

## Method and limits

- Read from READMEs, GitHub's API, and Anthropic's docs through a fetch
  tool that relays pages through a small model. Quotes are as relayed;
  check them before citing them further.
- samepage, memsaga, ai-memories and turbyho's claude-memory-sync were
  read twice, independently, and the reads agree. Everything else was
  read once.
- About 60 further repositories turned up only as search descriptions
  and were not read. Reddit was not searched successfully.
- Star and commit counts are from 2026-12-09 and move quickly.
- Nothing here was installed or run.
