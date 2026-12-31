# Global instructions (all projects, all machines)

This file is loaded on every machine through the one-line stub
`~/.claude/CLAUDE.md` that `conspire bootstrap` writes. Add your own
sections below the conspire ones.

## Session startup

A SessionStart hook (`conspire session-start`) injects a status block:
machine tag, project, and the project's memory state. Its `Claude:`
line says whether to show me the block. When it says to surface it,
put it at the top of your first reply, in exactly this form -- same
lines, same order, only the values after each colon change:

    *conspire session status:*
    - machine: <tag>
    - project: <path>
    - sync: in sync with origin
    - memory: version controlled -> <store path> (<N> files; all descriptions within 250 chars)
    - index: MEMORY.md <N>/200 lines (<P>%), <X>/25KB (<P>%) of Claude Code's load limit

The values come from the hook's `machine:`, `project:`, `sync:`,
`memory:` and `index:` lines -- same words, only lowercased. The
`index:` line appears only for a version-controlled store; omit it
when the hook omits it. Add nothing else to the block. After the block,
say what the `Claude:` line names as the problem.

If the hook says the project is unregistered, ask me --
version-controlled memory or opt out? -- and on my answer run
`conspire register` inside the project (it prompts for a name and
in/out). If it says to suggest `/memory-prune`, do so once, in your
first reply, after the block.

## Memory conventions

My memory stores live in a git repo managed by conspire. Session start
syncs automatically; session end does not -- when I wrap up a session
by asking whether memory is up to date, remind me to run
`conspire sync`.

For a project with a store in that repo, the hook prints the rules for
writing memories (machine tags, `description:`, `**Open:**`, `inbox/`)
after the status block; follow them. Add your own conventions here.
