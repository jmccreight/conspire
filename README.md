# conspire

You have multiple projects and/or multiple machines. Conspire brings
together your agent (primarily Claude Code) instruction files, settings, and auto-memory in one place: your private git repo, easily synced across machines.

## Benefits

- Your agent memories are valuable: back them up
- Your agent settings, configurations, and memories ensure continuity of experience: share them across machines and projects
- Your single source of memory: give yourself and your agents views across projects

## Why?

Claude Code's memory stays on one machine. From its
[memory docs](https://code.claude.com/docs/en/memory): "Auto memory is
machine-local. [...] Files are not shared across machines or cloud
environments." Requests for sync
([claude-code#87027](https://github.com/anthropics/claude-code/issues/87027),
open; [claude-code#56793](https://github.com/anthropics/claude-code/issues/56793),
closed for inactivity) have had no reply from Anthropic.

The conspire approach is simple: your project memories are stored as markdown and synced to your private git repo.

By putting these in one repo, we reap the additional benefits listed above.

Are we reinventing the wheel? Why not collaborate with its inventor? See [free_market.md](free_market.md) for some comparisons.

## How?

Prerequisites: git, python 3.12+ (stdlib only), bash (Git Bash on Windows). Put `~/.local/bin` on PATH if it isn't.

### TL;DR: overview

0. `git clone https://github.com/jmccreight/conspire.git ~/conspire`
1. `~/conspire/bin/conspire init --new ~/my_claude_memories; ~/conspire/bin/conspire bootstrap`
2. Manually reconcile any clashes with existing files under `~/.claude/` resulting from 1.
3. `conspire check`
4. Start an agent in a new project, agent prompts you to run `conspire register`, opt in.
5. Start an agent in an already registered project: session-start sync is triggered.
6. New ritual: tell the agent you are ending the session and to prepare memory, agent prompts you to run `conspire sync`.
7. Tell your agents how you want to write memories (ways that might be helpful for you to parse).
8. Watch your memory store limits and run the `/memory-prune` skill as needed.

## What else?

A problem we keep in check: Claude's (per-project) memory index is finite. Conspire monitors the situation and warns you when you're near the limit.

A project's `MEMORY.md` is the only memory file Claude Code loads at session start and it loads **only the first 200 lines or 25KB, whichever comes first, dropping the rest with no error** (recent versions of Claude Code may warn when the index is over the limit). `MEMORY.md` is an index: its lines point to other, specific memory files with descriptions of their contents. For example:

```
$ ls ~/my_claude_memories/memory/myproj/
MEMORY.md    build-env.md    release-plan.md

$ cat MEMORY.md
# Memory index

- [build-env](build-env.md) — Conda env is pws312; gfortran from Homebrew
- [release-plan](release-plan.md) — v2.1 waits on the netcdf fix
```

The agent opens other memory files only when the description lines look relevant.

```
$ cat build-env.md
---
name: build-env
description: Conda env is pws312; gfortran from Homebrew
metadata:
  type: project
---

Use the conda env pws312. gfortran comes from Homebrew, not conda.

**Why:** the conda gfortran fails to link netcdf on macOS.
```

In practice the 25KB fills before the 200 lines (because descriptions usually exceed 75 characters), but conspire keeps tabs on both and offers a skill to keep memory in check:

- **Description limit.** You set a maximum length for one
  `description:`, per store, in the memory repo's `prune-limits.tsv`
  (default 250 characters; at 250 characters per description, 25KB holds about 84 memories). The session-start status reports how many
  descriptions are over the limit.
- **Load limit.** conspire generates `MEMORY.md` at commit and refuses
  the commit if the result would exceed 200 lines or 25KB. The status
  block's `index:` line shows how full the index is, and the hook
  suggests pruning at 87%. Never edit `MEMORY.md` by hand; write a good
  `description:` instead. More in [DEVELOPER.md](DEVELOPER.md).
- **Pruning.** The `/memory-prune` skill proposes cuts: `**Open:**`
  bullets that git history suggests are done, references to things that
  no longer exist in the project, facts duplicated elsewhere, running
  logs to collapse, and long descriptions to shorten. It builds one
  report and applies only the items you approve. It also asks whether
  to change the store's description limit and edits `prune-limits.tsv`
  for you.

Both limits appear in the session-start status block. The hook tells
the agent to show you the block only when something needs you: the
project is unregistered, the memory repo is not in sync with its
origin, the machine tag is unset, a description is over the store's
limit, or the index is at 87% or more of the load limit. Here two
descriptions are over the limit and the index is at 89%:

```
conspire session status
  machine:  mylaptop
  project:  /Users/user_name/myproj
  sync:     in sync with origin
  memory:   VERSION CONTROLLED -> ~/my_claude_memories/memory/myproj (96 files; 2 descriptions over 250 chars)
  index:    MEMORY.md 97/200 lines (48%), 22.3/25KB (89%) of Claude Code's load limit
Claude: surface this block briefly in your first reply: 2 descriptions over 250 chars; index at 89% of the load limit. Suggest /memory-prune.
Memory rules for this store:
- Name the machine for any fact tied to one, and the clone if it matters.
- `description:` is the index entry: at most 250 characters, able to stand alone. Never edit MEMORY.md; it is generated.
- Put unfinished work under a line reading exactly `**Open:**`, one action per bullet.
- Ignore `inbox/`: unreviewed drafts from other tools, such as Kiro. When the user asks for a review, turn each draft into a proper memory or delete it.
- After changing a memory, remind the user to run `conspire sync`.
```

When nothing needs you, the line after the status lines reads
`Claude: no need to mention this.` The memory rules are printed for
every project that has a store in the memory repo, so they do not need
to be in your `CLAUDE.md`.

A second problem is unrelated to size: a memory that is no longer true
is still read as true by an agent. We suggest keeping your memories up to date and culling them on a regular basis. The `/memory-prune` skill is a simple start in that direction.

## Details

It's not particularly complex. The following introduction is intended to make the system quite transparent to the human user.

Conspire manages local references to your memory repo and remains separate from it. Your memory repo and its contents are known only to you.

Below, let `~/my_claude_memories` stand for wherever you locate your private memory repo; the name and location are yours to choose.

Also note that conspire commands are described below as being run by the human user and not the agent. Individual users may green-light agents to run conspire commands if they so choose.

### Install + bootstrap

Place conspire where you want it, e.g. `git clone https://github.com/jmccreight/conspire.git ~/conspire`.

Running

```
~/conspire/bin/conspire init --new ~/my_claude_memories
~/conspire/bin/conspire bootstrap
```

does approximately:

```
Existing files are moved aside, never merged (only if they differ):
  ~/.claude/CLAUDE.md       ---mv-->  ~/.claude/CLAUDE.md.pre-bootstrap.<timestamp>
  ~/.claude/settings.json   ---mv-->  ~/.claude/settings.json.pre-bootstrap.<timestamp>
  ~/.claude/output-styles/  ---mv-->  ~/.claude/output-styles.pre-bootstrap.<timestamp>/
  ~/.claude/skills/<name>/  ---mv-->  ~/.claude/skills/<name>.pre-bootstrap.<timestamp>/

Instruction files: ~/.claude/CLAUDE.md becomes a one-line file that
tells Claude Code to read the memory repo's copy instead (one per claude/*.md)
  ~/.claude/CLAUDE.md       contains  "@~/my_claude_memories/claude/CLAUDE.md"
  ~/.claude/<other>.md      contains  "@~/my_claude_memories/claude/<other>.md"

Settings, output styles: symlinks (copies on Windows)
  ~/.claude/settings.json   ---symlink-->  ~/my_claude_memories/claude/settings.json
  ~/.claude/output-styles/  ---symlink-->  ~/my_claude_memories/claude/output-styles/

Skills: one symlink per skill, from conspire's own skills/ and from
the memory repo's claude/skills/; the same name in both is an error
  ~/.claude/skills/memory-prune/  ---symlink-->  ~/conspire/skills/memory-prune/
  ~/.claude/skills/<yours>/       ---symlink-->  ~/my_claude_memories/claude/skills/<yours>/

Memory: nothing yet -- one project store (memory/<name>/) per project, created on register
  ~/my_claude_memories/memory/     empty
```

### Reconcile files in ~/.claude/

After install, you'll want to reconcile any files which were moved above. You could diff each `*.pre-bootstrap.*` file (listed above) against the memory repo's starter (`claude/CLAUDE.md`, `claude/settings.json`, etc.), copy what you want to keep into the memory repo, then delete the backup. Once you've finished this work, run `conspire check`.

Keep the **Session startup** part of the starter `CLAUDE.md` when you
reconcile: it tells the agent how to show the status block when the
hook asks for it, and to prompt you to register a new project.

The rules for writing memories are not in `CLAUDE.md`. The
session-start hook prints them for every project that has a store:
each memory file's `description:` is its index line and stays within
the store's limit, `MEMORY.md` is never edited, and unfinished work
goes under a line `**Open:**`, which helps collect work still in
progress (i.e. todos).

### Register a new project

Start Claude Code in the project as usual. The session-start hook (details in the next section) will see if the current project is registered and print the conspire status block of the following form:

```
  *conspire session status:*
    - machine: <tag>
    - project: <path>
    - sync: no upstream tracking info
    - memory: unregistered
```

A session started with no folder runs in a new folder under `Claude/scratch-workspaces/` each time; conspire treats those as opted out and never asks about them.

If the project is not yet registered, the agent will prompt you to run `conspire register`, from the project root directory. This command will ask you to:

- Set a canonical name for the project (default is project repo name): e.g. `myproj`
- Opt in or out from version-controlled memory

Your answers are stored in the memory repo's registry (`~/my_claude_memories/memory-registry.tsv`), one row per project, keyed on the git remote URL, so every clone on every machine
gets the same answer without asking again. The line for `myproj` opting in would be,
for example,

```
myproj  github.com/user/myproj  in  2026-10-01
```

If you opted in, this clone's Claude Code now writes memory into the
memory repo because `~/path/to/myproj/.claude/settings.local.json` is written to contain `"autoMemoryDirectory": "~/my_claude_memories/memory/myproj"` and the empty project store
`memory/myproj/` is created.

If you opted out, nothing else changes; memory stays in Claude Code's
default place, local to this machine (`~/.claude/projects/<encoded path>/memory/`).

Then you continue as normal.

At the end of the session comes your new ritual: ask the agent to prepare memory for a `conspire sync`, then the agent prompts you to run the sync (additional details below).

### Work on an already registered project: syncing explained

Start Claude Code in the project as usual. At session start, the hook in `settings.json` runs `conspire session-start`, which runs the same sync as `conspire sync` (shown below): it commits anything the last session left uncommitted, pulls, and pushes.

Then you'll see the conspire status block (shown in previous section). We'll assume the project is opted in below.

You'll work as usual. Claude reads and writes memories to `~/my_claude_memories/memory/myproj/` directly. Edits land in the working tree, uncommitted.

At wrap-up, you perform your new ritual: ask the agent to prepare memory for session end and sync. The agent will prompt you to run `conspire sync` (from anywhere), which performs the following:

```
cd ~/my_claude_memories
git add -A
git commit -m "sync from <machine tag>"    # pre-commit hook regenerates each MEMORY.md
git pull --ff-only
git push
```

## Known caveats

- **Keep the memory repo private.** All memory that lands in the
  memory repo is automatically shared (committed/pushed/pulled) at relatively high frequency via `conspire sync`. Be sure your memory repo is private and under your control. Nothing should be put in the repo that must not reach every machine.
- **`conspire sync` reports "cannot fast-forward"** when two machines
  have committed since they last agreed. In this case, `conspire sync` never merges for you; run `cd ~/my_claude_memories && git pull --rebase`. The design of one file per memory and a generated index makes such conflicts rare.
- **A project with no git remote** is registered by its path, so the
  registry row matches only on machines that share that exact path.
- **Installers that rewrite `~/.claude/CLAUDE.md`** (CodeGraph does)
  replace the one-line pointer with a real file. `conspire check`
  reports it. Fix: re-run `conspire bootstrap`, then copy what the
  installer wrote into the memory repo's `claude/CLAUDE.md`.
- **Cowork desktop sessions** ignore the `@` pointer in
  `~/.claude/CLAUDE.md`; a machine using Cowork needs a real file there.

For more details see [DEVELOPER.md](DEVELOPER.md).
