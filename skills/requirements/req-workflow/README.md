# req-workflow

Entry point for the requirements process: an incoming customer vision becomes a
frozen, machine-readable technical contract. One state machine, resumable across
sessions.

**User-invoked** through the `/requirements` command; also model-invoked when
you talk about requirements, PCRs or a stakeholder request.

## What it does

The process is a sequence of states, and the state lives in the record files
rather than in the agent's memory — so any session picks a PCR back up by
reading them.

```text
registered → elicitation → br_review → br_approved → technical → frozen
cancelled
```

It resolves which record you mean, reads its current state, classifies your
message into an event, and dispatches the matching phase skill.

| Record file                    | Holds                                                                                       |
| :----------------------------- | :------------------------------------------------------------------------------------------ |
| `01-vision.md`                 | PART A verbatim vision (immutable) + PART B Clarification Log (append-only)                 |
| `02-business.md`               | The BR document: `draft → proposed → approved` (or `rejected`), `revisions[]`, terms and stakeholder slices |
| `03-technical.yaml`            | Machine-readable REQs and the four pipeline gates                                           |
| `04-plan.md`                   | Phase 2: the development record (written by [req-develop])                                  |
| `requirements/glossary.md`     | Project-wide canonical glossary, append-only (`G-<nnn>`)                                    |
| `requirements/domains.md`      | Project-wide business-domain directory (`DOM-<nnn>`), append-only except `status`           |
| `requirements/stakeholders.md` | Project-wide stakeholder registry (`S-<nnn>`), rows immutable except `status`               |
| `requirements/prd.md`          | Flat product baseline: atomic `PRD-<nnn>` requirements with version history and BR sources   |

## Events

The event table is **enforced, not advisory**. An illegal transition is refused
with the list of legal events, never silently coerced.

| Say                        | Event       | Valid from                        |
| :------------------------- | :---------- | :-------------------------------- |
| new request, register this | `new`       | —                                 |
| let's continue, resume     | `continue`  | elicitation, br_review, technical |
| here are the answers       | `answers`   | elicitation                       |
| requirements approved      | `approve`   | br_review, technical              |
| changes, rework this       | `feedback`  | br_review, br_approved, technical |
| technical requirements     | `technical` | br_approved                       |
| freeze it                  | `freeze`    | technical                         |
| cancel / withdraw PCR      | `cancel`    | registered, elicitation, br_review, br_approved, technical, frozen |
| status                     | `status`    | any                               |

## Design decisions worth knowing

- **The vision is never rewritten.** PART A is stored as received, defects and
  contradictions included. Artifacts we author go into the record's
  `artifact_language`; raw customer text stays in its source language.
- **History is append-only.** PART B and `revisions[]` only grow. A correction
  is a new revision entry, never a destructive edit.
- **The registry is kept in step.** After every transition the `requirements/`
  registry row is updated with the new status and date.
- **Freezing has five conditions**, not one: the BR must be `approved`, the
  Assumptions Ledger must have no unresolved items, no glossary conflict may be
  open, every present BR `domain` must match an active directory row, and every
  BR must carry a valid PRD link. All are re-checked inside the phase skill.
- **Domains gate approval too.** `approve` validates every BR `domain` against
  `requirements/domains.md` before writing `approved`; the BR stays unapproved
  when the check fails.
- **The glossary is canonical once and snapshotted per PCR.** The registry
  header names the writable canon (`glossary:`) and, when the project already
  has a glossary, a read-only `glossary_ref:`. Each PCR copies the definitions
  it uses, so a frozen contract keeps its meaning even after the canon evolves.
- **Stakeholders live in a roster, the PCR keeps the interest.** Identity, role
  and authority are project-wide (`S-<nnn>`); what each side wants from _this_
  change stays in the PCR. Only ambiguous approval authority blocks — the named
  approver must resolve to exactly one active `decision-maker`, otherwise
  `approve` stops and asks. Everything else about the roster is a warning.
- **It writes files, it never commits.** Version control stays a human decision.
- **It always reports the record path** as the last thing, so resuming later is
  a copy-paste.
- **The product baseline is a separate service.** Every BR points to exactly
  one `PRD-<nnn>`; [req-prd] owns `requirements/prd.md`. Changing an existing
  requirement requires a separate explicit confirmation at `approve`.
- **Cancellation is not a deletion.** `cancel` rejects the PCR's pending or
  approved PRD versions and restores the previous effective version. It is
  refused after any REQ has `done` or `waived` evidence.
- **The PRD workflow is visible.** The status table in [req-prd] shows how a
  change moves from draft through approval and implementation to rejection.

## Scope

This shapes requirements; it does not write application code. Once a PCR is
frozen, development runs through [req-develop], and a scope change on a frozen
PCR comes back here as a new PCR — change control, not an edit.

## Install

```bash
# the whole pipeline
npx skills add gothchibjo/skills -g -a opencode

# or this entry point plus the phases it dispatches
npx skills add gothchibjo/skills --skill req-workflow --skill req-register \
  --skill req-elicitation --skill req-prd --skill req-technical-spec \
  -g -a opencode
```

The `/requirements` command wrapper is not installed by the CLI — copy
[command/requirements.md] by hand. See [docs/installation.md] for alternative
installation methods.

## Troubleshooting

| Symptom                         | Fix                                                                                                        |
| :------------------------------ | :--------------------------------------------------------------------------------------------------------- |
| It asks which PCR you mean      | Several records are open and your message named none. Name the id.                                         |
| "Illegal transition" on approve | The BR is not at `proposed` yet, or is already `approved`. Check `02-business.md`.                         |
| Approve refused                 | The approver does not resolve to one active `decision-maker`, or a BR `domain` is invalid. Both are named. |
| Approve refused after BR review | The PRD impact/diff was not explicitly confirmed, or req-prd `commit` found a conflict.                    |
| Freeze refused                  | BR not approved, an unresolved ledger item, a glossary conflict, an invalid BR `domain`, or a broken PRD link. All are named. |
| Cancel refused                  | A REQ already has `done` or `waived` evidence; create a remediation PCR instead.                           |
| A term means two things         | Expected stop: the conflict is a question, recorded as `(unresolved)` until you answer.                    |
| A phase skill seems unavailable | Correct: the phases are `disable-model-invocation` and are only loaded through this skill.                 |

## License

MIT. See [LICENSE].

<!-- refs -->

[req-develop]: ../req-develop/
[req-prd]: ../req-prd/
[command/requirements.md]: ../../../command/requirements.md
[docs/installation.md]: ../../../docs/installation.md
[LICENSE]: ../../../LICENSE
