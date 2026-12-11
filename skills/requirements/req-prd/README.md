# req-prd

Project-wide product-requirements baseline. [req-prd] is the only writer of
`requirements/prd.md`; it is a phase service, not a user-facing entry point.

**Not directly invocable.** The frontmatter sets
`disable-model-invocation: true` — loaded only through the requirements
pipeline.

## What it does

`prd.md` is a flat registry of atomic product requirements. Each requirement
has a stable `PRD-<nnn>` id and a version history. Each version points to one
Business Requirement:

```markdown
## PRD-014 — Передача сборки в QA

- status: approved
- domain: Управление релизом (DOM-001)
- current version: v2

### Current requirement

<text copied from the effective BR>

### Version history

| version | date | source | status | decision | event | note |
| :------ | :--- | :----- | :----- | :------- | :---- | :--- |
| v1 | 2026-12-04 | PCR-0001/BR-11 | implemented | approved | created | created and implemented |
| v2 | 2026-12-07 | PCR-0002/BR-20 | approved | approved | changed | delivery conditions clarified |
```

Every BR carries exactly one link:

```markdown
- prd: PRD-014
```

The operation is recorded in the PRD history, not duplicated in the BR.
The current text is copied from the latest effective BR; an approved removal
keeps the old text until its implementation is complete.

## Status workflow

The main `status` always describes the latest effective version. A `draft`
version is visible but does not replace the current requirement.

| Moment | PCR / BR | PRD version | Main PRD |
| :----- | :------- | :---------- | :------- |
| New request | PCR `registered` | none | unchanged |
| Interview | PCR `elicitation` | draft created or updated | unchanged; new PRD is `draft` |
| BR review | PCR `br_review`, BR `proposed` | `draft / pending` | unchanged |
| BR approved | PCR `br_approved`, BR `approved` | `approved` or approved removal | becomes `approved` |
| Technical contract | PCR `technical → frozen` | unchanged | unchanged |
| Plan | `planning → plan_approved` | unchanged | unchanged |
| Part of REQs verified | plan `verifying` | `partially implemented` | `partially implemented` |
| All REQs verified | plan `done` | `implemented` or completed removal `rejected` | follows the version |
| Cancel before BR approval | PCR `cancelled` | draft → `rejected / cancelled` | reverted |
| Cancel after approval, no implementation | PCR `cancelled` | approved → `rejected / cancelled` | reverted |
| Cancel after partial implementation | PCR `cancelled` refused | stays `partially implemented` | remediation required |

`waived` is a recorded exception, not evidence of implementation. While a
waived REQ remains, the PRD stays `partially implemented`.

## Operations

| Operation | Called by | Effect |
| :-------- | :-------- | :----- |
| `impact` | [req-elicitation] | find affected PRDs, allocate new ids, report conflicts |
| `draft` | [req-elicitation] | create or update one mutable draft version per BR |
| `commit` | [req-workflow] after explicit PRD confirmation | turn drafts into approved versions |
| `status-sync` | [req-verification] | reflect evidence as partial/implemented/rejected |
| `reject` | [req-workflow] on cancellation | reject pending/approved versions and restore the previous state |
| `validate` | any caller | run the deterministic registry check |
| `status` | [req-workflow] | compact counts and conflicts |

## Design decisions worth knowing

- **One PRD is one atomic requirement.** It is created by one BR and may later
  be changed by other BRs; every version points to exactly one BR.
- **The PRD does not invent wording.** Its text is copied from the effective BR.
  A second wording would be a second source of truth.
- **No `confirm` BRs.** A BR must create, change, remove or reinstate a product
  requirement. Work with no product effect is technical work, not a business
  requirement.
- **Non-functional requirements are asked about explicitly.** If a PCR has no
  functional change but carries a non-functional system requirement, the skill
  asks whether it belongs in the product baseline.
- **A draft is not a baseline.** It helps a parallel PCR see a conflicting
  change, but it never replaces the current requirement.
- **A cancelled change is not a removal.** Cancellation is
  `rejected / cancelled`; an approved removal is `rejected / approved` after it
  is implemented.
- **No audit or migration mode.** Reconstructing the baseline is a one-off
  historical activity outside this pipeline.

## Validation

```bash
python3 scripts/validate_prd.py --root <project-root>
```

The validator checks ids, version order, status/decision/event combinations,
BR links, source existence, current-version consistency, domains and orphan
rows. It prints one line on success and one error per problem on failure.
Records created before the product baseline existed have no `- prd:` links and
will fail this check until the one-off reconstruct replaces them.

## Install

Not installed on its own; it ships with the requirements pipeline.

```bash
npx skills add gothchibjo/skills -g -a opencode
```

## Troubleshooting

| Symptom | Fix |
| :------ | :-- |
| A BR has no `- prd:` line | Add the link; a BR without a product requirement is not a business requirement. |
| Two PCRs touch the same PRD | Resolve the conflict: merge, cancel one draft or sequence the changes. |
| `commit` refused | The PRD impact was not explicitly confirmed, or another open PCR holds the same PRD. |
| `reject` refused | Some REQ already has `done` or `waived` evidence; create remediation before cancelling. |
| Main status looks stale | Run `validate`; the main status must match the latest effective version. |

## License

MIT. See [LICENSE].

<!-- refs -->

[req-prd]: ./
[req-elicitation]: ../req-elicitation/
[req-workflow]: ../req-workflow/
[req-verification]: ../req-verification/
[LICENSE]: ../../../LICENSE
