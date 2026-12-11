# Installation

Every skill is a plain `SKILL.md` file with YAML frontmatter (`name`,
`description`), so anything implementing the [Agent Skills spec] can run them.

There are three alternative ways to install skills:

## Option 1: Ask your agent in the harness (easiest)

Give your agent the repository URL and ask it to install the skills you need on
its own. For example:

```text
Install skills from https://github.com/gothchibjo/skills for opencode. I need commit and all requirements workflow skills
```

The exact phrasing depends on your harness.

## Option 2: Use the `skills` CLI

```bash
# install everything globally for OpenCode
npx skills add gothchibjo/skills -g -a opencode

# install one skill
npx skills add gothchibjo/skills --skill commit -g -a opencode

# inspect before installing
npx skills add gothchibjo/skills --list

# also install for other agents
npx skills add gothchibjo/skills -g -a claude-code -a codex
```

By default the CLI creates a canonical copy and symlinks the agent directories
to it, so a single edit propagates everywhere. Use `--copy` if your setup does
not support symlinks.

| Option       | Effect                                                          |
| :----------- | :-------------------------------------------------------------- |
| `-g`         | install to the user directory instead of the project            |
| `-a <agent>` | target a specific agent (`opencode`, `claude-code`, `codex`, …) |
| `-s <name>`  | install specific skills by name, `'*'` for all                  |
| `--list`     | list available skills without installing                        |
| `--copy`     | copy files instead of symlinking                                |
| `-y`         | skip all prompts (CI)                                           |

Installation paths per agent:

| Agent       | Global path                  | Project path      |
| :---------- | :--------------------------- | :---------------- |
| OpenCode    | `~/.config/opencode/skills/` | `.agents/skills/` |
| Claude Code | `~/.claude/skills/`          | `.claude/skills/` |
| Codex       | `~/.codex/skills/`           | `.agents/skills/` |

## Option 3: Install manually

No tooling, full control.

### Copy the files

Download the skill directory you want:

```bash
REPO=https://raw.githubusercontent.com/gothchibjo/skills/main

mkdir -p ~/.config/opencode/skills/commit
for f in SKILL.md README.md; do
  curl -fsSL "$REPO/skills/commit/$f" -o ~/.config/opencode/skills/commit/$f
done
```

Or clone and copy:

```bash
git clone https://github.com/gothchibjo/skills.git
cp -r skills/commit ~/.config/opencode/skills/
```

The `README.md` next to each `SKILL.md` is documentation for humans and is
optional — agents only read `SKILL.md`.

### Symlink from a checkout (development)

If you are working on the skills themselves, symlink them into your agent
directory so edits take effect immediately, with no reinstall:

```bash
REPO=~/Documents/GitHub/gothchibjo/skills
ln -s "$REPO/skills/commit" ~/.config/opencode/skills/commit
```

Restart the agent session afterwards so it re-scans the skills directory.

## Commands are not installed by the CLI

The `skills` CLI installs skills only. The OpenCode command wrappers in
[command/] — `/commit`, `/mr`, `/requirements`, `/develop`, `/spec`,
`/observer`, `/gardener` — have to be copied by hand:

```bash
REPO=https://raw.githubusercontent.com/gothchibjo/skills/main
mkdir -p ~/.config/opencode/command
for c in commit mr requirements develop spec observer gardener; do
  curl -fsSL "$REPO/command/$c.md" -o ~/.config/opencode/command/$c.md
done
```

Each one is a few lines: a description and a pointer to the matching skill.

## Agents are not installed by the CLI

[agents/] holds OpenCode subagent definitions — Markdown files with a
frontmatter block and the system prompt as the body. The `skills` CLI installs
skills only, so copy the agents by hand:

```bash
REPO=https://raw.githubusercontent.com/gothchibjo/skills/main
mkdir -p ~/.config/opencode/agents
for a in reviewer researcher; do
  curl -fsSL "$REPO/agents/$a.md" -o ~/.config/opencode/agents/$a.md
done
```

For a project-local agent, write the same file to `.opencode/agents/` and commit
it with the project. To develop an agent from a checkout, symlink it:

```bash
REPO=~/Documents/GitHub/gothchibjo/skills
ln -s "$REPO/agents/reviewer.md" ~/.config/opencode/agents/reviewer.md
ln -s "$REPO/agents/researcher.md" ~/.config/opencode/agents/researcher.md
```

OpenCode scans the agents directory at session start. A file that does not
appear as a subagent is in the wrong directory or has invalid YAML frontmatter.
See [agents/README.md] for each agent's behaviour and configuration.

## Verifying an install

```bash
npx skills list          # what the CLI thinks is installed
npx skills add gothchibjo/skills --list   # what the repo offers
```

In the agent itself, ask for the skill by name. A skill that does not appear is
almost always a wrong directory, a missing `name`/`description` in the
frontmatter, or a session that started before the file was copied.

## Requirements pipeline

`req-workflow` and `req-develop` write into `requirements/` in whichever project
you are working in, and expect that directory to be a normal, committed part of
that project. Nothing is global state. The development phase adds `04-plan.md`
to the same folder. See the catalogue in the root [README] for the family and
its gates.

<!-- refs -->

[Agent Skills spec]: https://agentskills.io
[command/]: ../command/
[agents/]: ../agents/
[agents/README.md]: ../agents/README.md
[README]: ../README.md
