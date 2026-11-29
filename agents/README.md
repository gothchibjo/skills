# Agents

OpenCode subagent definitions for this repository. Each agent is a Markdown file
whose frontmatter is the configuration and whose body is the system prompt.

| Agent                         | Mode       | Access    | Purpose                                                         |
| :---------------------------- | :--------- | :-------- | :-------------------------------------------------------------- |
| [`reviewer`](reviewer.md)     | `subagent` | read-only | Independent review of code, docs, requirements, processes       |
| [`researcher`](researcher.md) | `subagent` | read-only | Research on technologies, standards and practices, with sources |

This file documents both agents for humans and is not loaded by OpenCode.

## reviewer

An independent, read-only reviewer for implementations, architecture,
documentation, requirements and business processes.

### What the reviewer does

The reviewer evaluates work that already exists and reports defects,
inconsistencies, omissions and risks before the work is accepted. It is an
evaluator, not an implementation assistant: it never edits files, never runs
commands and never fixes what it finds.

Every finding carries an ID, a severity, a location, an impact and a
recommendation, and the report ends with one of four verdicts.

### Reviewer operating mode

| Property   | Value                                           |
| :--------- | :---------------------------------------------- |
| Mode       | `subagent`                                      |
| Access     | read-only — `edit` and `shell` are denied       |
| Steps      | 20                                              |
| Invocation | delegation from a primary agent, or `@reviewer` |
| Definition | [`reviewer.md`](reviewer.md)                    |

### What it reviews

| Domain                   | Focus                                                                 |
| :----------------------- | :-------------------------------------------------------------------- |
| Software implementation  | Correctness, edge cases, security, data integrity, concurrency, tests |
| Architecture and design  | Boundaries, coupling, resilience, overengineering                     |
| Technical documentation  | Accuracy, completeness, consistency with the implementation           |
| Policies and regulations | Clarity, responsibilities, conflicts, enforceability                  |
| Requirements and specs   | Testability, ambiguity, acceptance criteria, traceability             |
| Business processes       | Roles, sequencing, decision paths, handoffs                           |

Only the criteria of the identified domains are applied. A review that needs
context it does not have ends as **Inconclusive** rather than as a guess.

### Severity levels

| Severity | Meaning                                                                |
| :------- | :--------------------------------------------------------------------- |
| Critical | Fundamental defect or severe operational/security risk                 |
| High     | Significant defect or violation of an important requirement            |
| Medium   | Incorrect behaviour in specific scenarios or substantial quality issue |
| Low      | Minor defect with limited impact                                       |
| Info     | Observation or improvement recommendation                              |

### Final assessment

- **Approved** — no significant defects identified.
- **Approved with observations** — no blocking defects; minor issues remain.
- **Changes required** — significant defects must be addressed.
- **Inconclusive** — insufficient information for a reliable assessment.

### Invoking the reviewer

Ask the primary agent to delegate to it:

```text
Use the reviewer subagent to review the changes made in this task.
```

Or address it directly, where your harness supports agent mentions:

```text
@reviewer Review this architectural design and list its weaknesses.
```

The agent cannot run `git` or tests — shell access is denied by design. It sees
the files as they are on disk, not a diff. State the scope explicitly, and paste
the diff or the change summary when the review depends on what changed.

### Adapting the reviewer

- **Model.** Add `model: provider/model#variant` to pin a model. Without it the
  subagent inherits the parent session's model.
- **Budget.** `steps: 20` caps the number of model steps. Raise it for large
  reviews, lower it for quick checks.
- **Permissions.** The `edit` and `shell` deny rules are what make the reviewer
  read-only. To let it inspect diffs, allow a narrow shell rule instead of
  removing the deny:

  ```yaml
  permissions:
    - action: edit
      resource: "*"
      effect: deny
    - action: shell
      resource: "*"
      effect: deny
    - action: shell
      resource: "git diff *"
      effect: allow
  ```

  The last matching rule wins, so the exception must come after the deny.

- **Language.** The last line of the prompt tells the agent to answer in the
  user's language. Remove it to force a single review language.

## researcher

A read-only researcher that investigates a question and reports findings with
sources, versions and confidence.

### What the researcher does

The researcher answers questions about technologies, standards, methodologies
and practices. It reads the local project first, then external sources, and
returns a report rather than a change.

It is the counterpart to the reviewer: the reviewer judges what already exists,
the researcher brings in what does not yet exist in the conversation —
documented behaviour, alternatives, constraints and prior art.

### Researcher operating mode

| Property   | Value                                             |
| :--------- | :------------------------------------------------ |
| Mode       | `subagent`                                        |
| Access     | read-only — `edit` and `shell` are denied         |
| Steps      | 25                                                |
| Invocation | delegation from a primary agent, or `@researcher` |
| Definition | [`researcher.md`](researcher.md)                  |

### What it researches

| Domain              | Examples                                                       |
| :------------------ | :------------------------------------------------------------- |
| Technology          | Capabilities, limitations, versions, migration paths           |
| Standards and specs | RFCs, W3C, ISO/IEC, vendor specifications                      |
| Practices           | Architectural patterns, process models, methodologies          |
| Documentation       | Reference docs, changelogs, release notes, issue trackers      |
| Compliance          | Named obligations and their sources, within their jurisdiction |

Every claim is labelled as a documented fact, a source-derived inference or the
agent's own judgement. Statements that come from model knowledge rather than a
retrieved source are flagged.

### How it reports

The report has six parts: **Summary** (the direct answer and confidence),
**Findings** (numbered, each with source, basis and applicability), **Options
Comparison** (when a choice is involved), **Recommendation** (when asked),
**Sources** (URL, version, date) and **Limitations and Open Questions**.

Confidence is **High**, **Medium** or **Low**, with the reason stated. Sources
are judged on authority, recency, applicability and independence; when they
disagree, the disagreement is reported rather than resolved silently.

### Invoking the researcher

```text
Use the researcher subagent to compare the ways to manage a home network
centrally, and report the trade-offs with sources.
```

```text
@researcher What does the current Go release documentation say about
structured logging in the standard library? Check the version in go.mod.
```

State the decision the research serves. Without it the agent cannot tell which
criteria matter, and the report becomes a survey rather than research.

### Adapting the researcher

- **Model.** Research is mostly reading and synthesis. A cheaper model is
  usually adequate; pin a stronger one only for architecture-level comparisons.
- **Budget.** `steps: 25` allows several rounds of searching. Lower it for a
  single lookup, raise it for multi-source comparisons.
- **Shell.** Denied by default, so the agent cannot run `gh`, `curl` or test
  commands. To let it query a package registry or a repository, add a narrow
  allow rule after the deny, as shown for the reviewer above.

## Install

OpenCode reads agent definitions from `~/.config/opencode/agents/` (global) or
`.opencode/agents/` (project). Copy the files:

```bash
REPO=https://raw.githubusercontent.com/gothchibjo/skills/main
mkdir -p ~/.config/opencode/agents
for a in reviewer researcher; do
  curl -fsSL "$REPO/agents/$a.md" -o ~/.config/opencode/agents/$a.md
done
```

For a project-local agent, write the same file to `.opencode/agents/` and commit
it with the project.

If you work on the agents themselves, symlink the checkout instead:

```bash
REPO=~/Documents/GitHub/gothchibjo/skills
ln -s "$REPO/agents/reviewer.md" ~/.config/opencode/agents/reviewer.md
ln -s "$REPO/agents/researcher.md" ~/.config/opencode/agents/researcher.md
```

Restart the session afterwards so OpenCode rescans the agents directory. See the
[installation guide] for the other artifacts in this repository.

## Troubleshooting

| Symptom                                | Fix                                                                                                                  |
| :------------------------------------- | :------------------------------------------------------------------------------------------------------------------- |
| The agent is not offered as a subagent | The file must be in `~/.config/opencode/agents/` or `.opencode/agents/`; check the YAML frontmatter parses.          |
| It edits files anyway                  | The `edit` deny rule is missing or comes before a broader allow rule. Last matching rule wins.                       |
| It cannot see what changed             | Shell is denied, so it cannot run `git diff`. Paste the diff or describe the scope in the request.                   |
| Findings are vague                     | The request lacked context or acceptance criteria. Say what the work was supposed to do and which conventions apply. |
| It reports preferences as defects      | Ask for the evidence and impact of each finding; the prompt requires both.                                           |
| Research has no sources                | Ask for the source list explicitly and treat a missing URL as an unverified claim.                                   |
| Research cites the wrong version       | Name the version in the request, or ask it to read the manifest first.                                               |

## License

MIT. See [LICENSE].

<!-- refs -->

[LICENSE]: ../LICENSE
[installation guide]: ../docs/installation.md
