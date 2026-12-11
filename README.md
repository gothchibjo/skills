# Skills

Agent skills for coding agents.

Small, composable instruction sets. Each one gives your agent a repeatable
process for something worth doing the same way twice — opinionated where it
matters, deliberately boring everywhere else.

They are plain `SKILL.md` files, they work with any model, and they are meant to
be adapted rather than obeyed.

## Inspiration

This repository is **inspired by [mattpocock/skills]** — "Skills for Real
Engineers". Its README, its split between user-invoked and model-invoked skills,
its frontmatter conventions and the `npx skills add` installation flow all
follow that work. Some skills here are vendored from it with full MIT
attribution; see [THIRD_PARTY_NOTICES.md].

If you like this, go read his repo — it is a superset, and a better tour of the
ideas.

## Install

There are three alternative ways to install skills: ask your agent in the
harness, use the `skills` CLI, or install manually. See the [installation guide]
for all details.

Quick example with the CLI:

```bash
# everything, globally, for OpenCode
npx skills add gothchibjo/skills -g -a opencode

# just one skill
npx skills add gothchibjo/skills --skill commit -g -a opencode
```

Skills are plain `SKILL.md` files with YAML frontmatter, so anything that speaks
the [Agent Skills spec] can run them.

## Catalogue

### Available

| Skill                | Model          | Command         | What it does                                                                                                                                                 |
| :------------------- | :------------- | :-------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [commit]             | may pick it up | `/commit`       | Conventional Commits message from the diff, then commits.                                                                                                    |
| [grill-me]           | never          |                 | Relentless interview to sharpen a plan or design. Vendored from mattpocock/skills.                                                                           |
| [grilling]           | may pick it up |                 | The reusable interview primitive behind `grill-me`. Vendored from mattpocock/skills.                                                                         |
| [merge-request]      | never          | `/mr`           | Opens a merge/pull request from the current branch to the default or given branch, with a commit-style title and description.                                |
| [pattern-observer]   | may pick it up | `/observer`     | Reads the git history for repeated work and proposes the skill that should capture it; also flags skills that grew by accretion.                             |
| [req-workflow]       | may pick it up | `/requirements` | Phase 1 entry point. Registers a customer vision as a PCR, elicits clarifications, approves business requirements, generates and freezes the technical spec. |
| [req-register]       | never          |                 | Creates the PCR record: vision verbatim as PART A, empty clarification log, skeletons.                                                                       |
| [req-elicitation]    | never          |                 | Runs the clarification interview, appends every round to PART B, writes the business requirements once the frontier is empty.                                |
| [req-technical-spec] | never          |                 | Deterministic BR to REQ mapping, coverage report, YAML validation, the requirement-freeze gate.                                                              |
| [req-develop]        | may pick it up | `/develop`      | Phase 2 entry point. Plans from a frozen contract, requires plan approval, guards every step, gates completion on evidence.                                  |
| [req-plan]           | never          |                 | Per-REQ task breakdown, topological order, the evidence each REQ must produce, the plan-approval gate.                                                       |
| [req-guards]         | never          |                 | Checks `guard_conditions` before each implementation step and blocks on violations.                                                                          |
| [req-verification]   | never          |                 | Closes each REQ only with matching evidence; builds the BR to REQ to evidence chain.                                                                         |
| [skill-gardener]     | may pick it up | `/gardener`     | Ages skills in and out: archives the unused, restores what was archived by mistake, deletes what has rotted.                                                 |
| [srs]                | may pick it up | `/spec`         | The product's living, as-built requirements specification; also the optional spec layer of the requirements pipeline.                                        |

## The requirements pipeline

Some of these skills are one process in two phases: `req-workflow` takes an
incoming vision to a frozen contract, `req-develop` takes that contract to
verified code. They only make sense installed together, and the phase skills are
never invoked on their own — the entry point dispatches them.

States live in the record files, never in the agent's memory, so any session
resumes a PCR by reading the folder. Four gates hold the process together:
`requirement_freeze` → `plan_approval` → `guard_conditions` →
`verification_evidence`.

The pipeline can optionally keep a living, as-built specification through [srs]:
set `spec:` in the registry header, and a fifth gate, `spec_synced`, holds
`complete` until the spec reflects the contract. Without `spec:`, the pipeline
behaves exactly as before.

**[skills/requirements/README.md]** — the state diagram, the record layout,
which skill dispatches which, and the gates.

## Keeping the catalogue honest

`pattern-observer` and `skill-gardener` are a pair, and both work off the same
`.skill-usage.json` file the skills write on completion. The observer proposes
the skill a repeated piece of work should become, and flags skills that have
accumulated patches until they need a refactor. The gardener reads the same
usage data and ages skills out — archive after three months unused, restore
after a month, delete after six.

Both ask before touching anything, and both leave skills with
`metadata.protected: "true"` alone. Set that flag on a skill that is part of the
tooling rather than your work: an entry point, a skill that a command depends
on, anything whose absence would break the others.

## Commands

OpenCode command wrappers live in [command/]. The `skills` CLI does not install
these — they are a few lines each and trivially copied by hand.
`docs/installation.md` has the one-liner.

| Command          | Skill              | Purpose                                         |
| :--------------- | :----------------- | :---------------------------------------------- |
| `/commit [push]` | `commit`           | Generate a commit message and commit.           |
| `/mr [target]`   | `merge-request`    | Open a merge request for the current branch.    |
| `/requirements`  | `req-workflow`     | Drive the requirements state machine.           |
| `/develop`       | `req-develop`      | Drive the development state machine.            |
| `/spec`          | `srs`              | Maintain the living requirements specification. |
| `/observer`      | `pattern-observer` | Find repeated work worth a skill.               |
| `/gardener`      | `skill-gardener`   | Archive and restore skills by usage.            |

## Agents

OpenCode subagent definitions live in [agents/]. They are not skills: the
`skills` CLI does not install them, so copy the files by hand — same as the
command wrappers.

| Agent        | Mode       | Access    | Purpose                                                                 |
| :----------- | :--------- | :-------- | :---------------------------------------------------------------------- |
| [reviewer]   | `subagent` | read-only | Independent review of code, docs, requirements, architecture, processes |
| [researcher] | `subagent` | read-only | Research on technologies, standards and practices, with sources         |

**[agents/README.md]** — what each agent does, how it reports, how to install
and adapt it.

## License

MIT. See [LICENSE]. Vendored third-party skills keep their own copyrights in
[THIRD_PARTY_NOTICES.md].

<!-- refs -->

[mattpocock/skills]: https://github.com/mattpocock/skills
[THIRD_PARTY_NOTICES.md]: THIRD_PARTY_NOTICES.md
[installation guide]: docs/installation.md
[Agent Skills spec]: https://agentskills.io
[commit]: skills/commit/
[grill-me]: skills/grill-me/
[grilling]: skills/grilling/
[merge-request]: skills/merge-request/
[pattern-observer]: skills/pattern-observer/
[req-workflow]: skills/requirements/req-workflow/
[req-register]: skills/requirements/req-register/
[req-elicitation]: skills/requirements/req-elicitation/
[req-technical-spec]: skills/requirements/req-technical-spec/
[req-develop]: skills/requirements/req-develop/
[req-plan]: skills/requirements/req-plan/
[req-guards]: skills/requirements/req-guards/
[req-verification]: skills/requirements/req-verification/
[srs]: skills/srs/
[skill-gardener]: skills/skill-gardener/
[skills/requirements/README.md]: skills/requirements/README.md
[command/]: command/
[agents/]: agents/
[reviewer]: agents/reviewer.md
[researcher]: agents/researcher.md
[agents/README.md]: agents/README.md
[LICENSE]: LICENSE
