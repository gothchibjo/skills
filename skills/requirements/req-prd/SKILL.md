---
name: req-prd
description:
  "Maintain the product-requirements baseline in requirements/prd.md: analyse
  the impact of a PCR on existing requirements, draft and commit approved
  versions, synchronise implementation status, reject cancelled changes and
  validate the registry. Phase service of req-workflow; load only through the
  requirements entry points."
disable-model-invocation: true
metadata:
  protected: "true"
  copyright: "© 2026 github.com/gothchibjo"
---

# Phase service: product requirements baseline

`req-prd` is the only writer of `requirements/prd.md`. It has no state machine
of its own: the caller owns the event and passes the PCR, BR ids and operation.
It is called by `req-workflow`, `req-elicitation`, `req-technical-spec` and
`req-verification`. Cost rules R1–R6 from req-workflow apply.

## Record: `requirements/prd.md`

One flat registry, one section per product requirement. The file is created on
the first PRD. Ids are `PRD-<nnn>`, allocated from the highest existing number
and never reused. A PRD id identifies one atomic requirement for its whole
life; a change adds a version, it does not create a second PRD unless the BR
defines a different requirement.

```markdown
## PRD-014 — Передача сборки в QA

- status: approved
- domain: Управление релизом (DOM-001)
- current version: v2

### Current requirement

<description copied from the latest effective BR>

- acceptance criterion: ...
- acceptance criterion: ...

### Version history

| version | date | source | status | decision | event | note |
| :------ | :--- | :----- | :----- | :------- | :---- | :--- |
| v1 | 2026-12-04 | PCR-0001/BR-11 | implemented | approved | created | requirement created and implemented |
| v2 | 2026-12-07 | PCR-0002/BR-20 | approved | approved | changed | delivery conditions clarified |
```

- `status`: `draft | approved | partially implemented | implemented | rejected`.
- `decision`: `pending | approved | cancelled`.
- `event`: `created | changed | removed | reinstated`.
- `source`: always `PCR-<nnnn>/BR-<n>`.
- `domain` is optional: omit it when none applies; when present it is the term
  and id of one `active` row in `requirements/domains.md`.
- `note` is a short phrase without a pipe character; the table is the machine
  boundary, so do not put prose there.

The **current requirement** is copied from the latest effective BR, including
its business acceptance criteria. Never re-word it here. A `draft` version does
not replace the current text or the main `status`; its proposed text lives in
the BR and in the impact report. The one exception is an approved removal that
is not yet implemented: its text stays current until `status-sync` marks the
removal complete.

When a removal is fully implemented, the current requirement reads
`Не действует. Удалено PCR-<nnnn>/BR-<n>.` and the main status is `rejected`.
Before that, the requirement remains present with status `approved` or
`partially implemented`.

### Main status

An **effective version** is one with `decision: approved`.
That includes a completed removal (`status: rejected`, `decision: approved`);
a cancelled proposal (`decision: cancelled`) is never effective.

- If effective versions exist, the main status is the status of the latest one.
- If none exist and a draft exists, the main status is `draft`.
- If none exist and no draft remains, the main status is `rejected`.

`current version` is the latest effective version, or the latest version when
no effective version exists. `draft` and `cancelled` versions never become the
current version of an active PRD.

## Operations

The caller passes `operation`, `pcr`, and the BR ids in scope. Read only the
spans needed: the BR blocks, candidate PRD sections found by grep, and the
relevant history rows.

### `impact` — read-only analysis

Given proposed BRs — including candidates not yet written to `02-business.md` —
find the PRD each one creates, changes, removes or reinstates. Return:

- search by title, key terms, domain and acceptance criteria, not by an id the
  BR does not have yet; list every plausible existing PRD, including ambiguous
  matches, and let the caller put the choice to the user;
- one proposed mapping per BR: `BR-<n> → PRD-<nnn>` (new ids allocated from the
  registry only when the BR defines a new requirement; when `prd.md` is absent,
  the first id is `PRD-001`);
- the current text and status of every existing PRD in scope;
- conflicts with other open PCRs, as described below;
- conflicts with the current baseline that need an explicit user decision;
- a question when the PCR has no functional product change but carries
  non-functional system requirements: ask whether those requirements belong in
  the product baseline. Never drop them silently.

Do not write here. `draft` records the mapping the caller accepted.

### `draft` — record a proposed version

For each BR, create or update **one mutable draft version**:

- new requirement → create the PRD section with `status: draft`, a `v1` row
  with `decision: pending` and `event: created`; the section's current text is
  the draft BR text because no effective version exists yet;
- existing requirement → append one draft row with `decision: pending` and
  `event: changed`, `removed` or `reinstated`; the effective text stays
  untouched;
- a repeat for the same BR updates that draft row in place; it never creates a
  `v2`, `v3` for successive wording revisions.

The operation is recorded in the PRD history, not in the BR. The BR carries one
link only: `- prd: PRD-<nnn>`.

If another PCR has a draft version, or an approved version that is not yet
implemented, on the same PRD, stop and report the conflict. The caller must
resolve it before drafting. At most one draft version may exist per PRD; if two
BRs in the same PCR map to the same PRD, they are not atomic enough to stay
separate.

### `commit` — apply approved BRs

Requires the caller's explicit confirmation of every changed PRD. For each
draft version:

Re-check the concurrency rule first. Never commit a version on top of a draft
or an unimplemented approved version from another PCR.

- `created`, `changed`, `reinstated` → `status: approved`,
  `decision: approved`;
- `removed` → `status: approved`, `decision: approved` until the removal is
  implemented; the current text stays until `status-sync` finishes the removal.

Copy the approved BR title, description and business acceptance criteria into
the current requirement. Recompute the main status. A commit never rewrites an
older version and never edits a BR.

### `status-sync` — reflect evidence

For each PRD version sourced by the PCR's BRs, read the REQs traced to that BR
and the Evidence Matrix:

- skip a version whose `decision` is `pending` or `cancelled`;
- all REQs `done` → `implemented` (or `rejected` for a completed removal);
- at least one `done` or `waived`, but not all `done` → `partially implemented`;
- no evidence yet → keep `approved`.

A `waived` REQ prevents `implemented`: the product behaviour is accepted as an
exception, not proven. `status-sync` changes only the version status and the
resulting main status/current text; `source`, `decision` and `event` stay put.
For a completed removal, replace the current text with
`Не действует. Удалено PCR-<nnnn>/BR-<n>.`.

### `reject` — cancel a PCR

Refuse if any REQ of the PCR has `done` or `waived` evidence. Otherwise, for
every version sourced by the PCR:

- `decision: pending` or `approved` → `status: rejected`,
  `decision: cancelled`;
- keep the row and its event as history;
- recompute the main status; if the cancelled version was an approved change,
  the previous effective version becomes current again;
- for a new PRD with no previous version, replace the current text with
  `Не действует. Предложение отменено вместе с PCR-<nnnn>/BR-<n>.`.

A new PRD whose only version is cancelled ends with main status `rejected`.
If a BR already carries a `- prd:` link but has no version row, report the
inconsistency instead of inventing a PRD. That state means the PCR never
completed `req-prd draft`; the entry point must repair or discard the BR record.

### `validate` — deterministic check

Run:

```bash
python3 <skill-dir>/scripts/validate_prd.py --root <project-root>
```

Fix every reported error before approval, freeze or completion. The validator
checks ids, version order, statuses, decisions, events, sources, BR links,
current-version consistency, domains and the absence of orphan rows.

### `status` — compact report

Read section headings and front fields, not the whole file. Return counts by
main status, open drafts, conflicts and the PRD ids touched by the PCR. The
entry point relays it. If `prd.md` does not exist yet, report zero PRDs and no
conflicts; do not create the file just to answer `status`.

## Hard rules

1. Every BR carries exactly one `- prd: PRD-<nnn>` line. A BR with no PRD is
   not a business requirement; a BR with two PRDs is not atomic.
2. There is no `confirm` BR. If a PCR changes no product behaviour and has no
   included non-functional requirement, it is technical work, not a
   requirements PCR; the entry point cancels it with that reason.
3. A non-functional requirement is included only after an explicit question and
   answer. It then follows the same BR→PRD path.
4. The PRD text is copied from the BR. Do not maintain a second wording.
5. History rows are append-only. Only a `draft` row may be edited before it is
   committed or rejected.
6. Do not add an audit, reconstruct or migration mode here. Those are one-off
   activities outside the requirements pipeline.
7. Never edit `01-vision.md`, `02-business.md`, `03-technical.yaml` or
   `04-plan.md`; the caller owns those transitions.

## Report back to the caller

Return `outcome`, changed paths, the PRD ids and versions touched, blockers and
the text the user must see (the impact/diff report, a conflict question, a
validation error). Do not address the user directly; the entry point relays the
report.
