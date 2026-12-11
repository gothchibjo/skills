---
name: req-develop
description:
  "State machine for developing a frozen contract (03-technical.yaml, status:
  frozen): plan from the frozen spec, require plan approval, guard each
  implementation step, gate completion on verification evidence. The single entry
  point for Phase 2 — /develop routes here, as do 'let's continue', 'write a
  plan', 'plan approved', 'implement REQ-010', 'PCR-0001 status', 'all REQs
  closed'. Not for requirements shaping."
metadata:
  protected: "true"
  copyright: "© 2026 github.com/gothchibjo"
---

# Development state machine: frozen spec → plan → guarded code → evidence

One continuous, resumable process. Runs only in a repo whose
`requirements/PCR-NNNN-<slug>/03-technical.yaml` is `frozen`. State lives in the
record files, never in memory; any session resumes by reading them.

## Record layout (Phase 2 additions)

- `requirements/README.md` — registry (unchanged: it tracks the requirements
  process; the development status does not rewrite its rows).
- `.../01-vision.md` — canonical requirements `status`; must be `frozen` before
  development starts.
- `.../03-technical.yaml` — the frozen contract: 15+ `requirements[]`,
  `pipeline_gates`, and an optional `glossary` block of load-bearing term
  definitions. When the optional spec layer is on (`spec:` in the registry
  header), the contract also carries `spec_effects` and the fifth gate
  `spec_synced`. **Contract texts are sealed** — including the glossary
  definitions and `spec_effects`: gate flags inside `pipeline_gates` are
  execution bookkeeping and may flip; REQ
  `title/description/acceptance_criteria/...`, glossary definitions and the
  declared spec effects may NOT be edited (change control → REQ-015). When the
  block is present, it outranks `requirements/glossary.md`, which may have moved
  on.
- `.../04-plan.md` — the development execution record. Front matter `status` is
  the canonical development state; body holds the plan, the guard log, and the
  evidence matrix.

## States (canonical, in `04-plan.md` front matter `status`)

`planning → plan_approved → implementing → verifying → done` (`blocked` is a
transient state set by req-guards on a guard violation and left via `resume`).
When the spec layer is on, `done` also requires the fifth gate, `spec_synced`.

## 1. Resolve the target record

- Message names `PCR-<nnnn>` → that record.
- Message names `REQ-<n>` → the record whose frozen `03-technical.yaml` defines
  it.
- No id and exactly one frozen record → it. No id and several → list them, ask
  which.
- No frozen record at all → refuse: development needs a frozen contract (see
  req-workflow).

## 2. Read state before acting — metadata only

Read `01-vision.md` `status`, the top-level keys of `03-technical.yaml` and
`pipeline_gates`, and `04-plan.md` front matter. Report every gate present in
`pipeline_gates`, including the optional `spec_synced`: a status answer must say
whether the living-spec step is still owed. Open REQs = every id from
`grep -n 'id: REQ-' 03-technical.yaml` minus the ids that already carry a
`done`/`waived` row in the Evidence Matrix — planned-but-unstarted REQs have no
matrix row, so the matrix alone cannot answer it. The REQ bodies belong to the
phase that works on that REQ.

## 3. Classify the event (priority order)

| User phrase →                                       | Event        | Valid from                         | Result                                                          |
| :-------------------------------------------------- | :----------- | :--------------------------------- | :-------------------------------------------------------------- |
| plan / plan the development / write a plan          | plan         | — (record must be frozen)          | planning (04-plan.md written from the frozen spec)              |
| plan looks good / plan approved / I approve         | plan_approve | planning                           | plan_approved (`plan_approval` gate passed)                     |
| implement / start / continue / work on REQ-00x (…)  | implement    | plan_approved, blocked, verifying¹ | implementing (guards pre-checked by req-guards)                 |
| blockers cleared / conditions met / resume          | resume       | blocked                            | implementing (guards re-checked; stays blocked while failing)   |
| REQ-00x is done / here is the evidence / verify (…) | verify       | implementing                       | verifying (req-verification builds the evidence matrix)         |
| all REQs closed / contract complete / finish        | complete     | verifying                          | done (evidence gate passed, plus `spec_synced` when configured) |
| status / what's next                                | status       | any                                | —                                                               |

Unrecognized message against a frozen record: infer the most consistent event;
if the transition is illegal, refuse and list the legal events — never silently
coerce. The table is enforced, not advisory.

A message naming several REQs is one event with several REQs, not a loop of
events: the phase checks and records them in one pass over the contract.

¹ `verifying` is an interleaved state, not a terminal one: once `verify` has
run, `implement` is still legal while REQs remain open, and returns the record
to `implementing`. `complete` is the only way to close the contract from
`verifying`.

Invariants: development never runs while `01-vision.md` is not `frozen`; it
never edits `03-technical.yaml` beyond the `pipeline_gates` flags; any deviation
from the frozen REQ texts or `spec_effects` is change control → a new PCR via
req-workflow, not an edit. When the spec layer is on, the only write to the spec
is `srs apply` at `complete`; the document is never hand-edited in Phase 2.

## 4. Dispatch and persist

Call the Skill tool with the phase name, passing context: record path, event,
the REQ ids in scope, any pasted evidence/plan text. Do not restate the contract
in the dispatch — the phase reads the REQ blocks it needs.

- `plan` → `req-plan`; on success status `planning`. If a plan already exists in
  `planning`, re-enter anyway (fresh plan draft).
- `plan_approve` → `req-plan`; it flips `plan_approval` and sets status
  `plan_approved` — only with human approval.
- `implement` → `req-guards`; it pre-checks guard conditions for the REQs to be
  worked on. If blocked, status `blocked`; else `implementing`.
- `resume` → `req-guards`; it re-checks guards and sets `implementing` again, or
  keeps `blocked`.
- `verify` → `req-verification`; it appends the evidence, sets `04-plan.md`
  `status: verifying`, and closes the REQs it has evidence for.
- `complete` → `req-verification`; it flips `verification_evidence`, applies
  `spec_effects` and flips `spec_synced` when the spec layer is on, and sets
  `done` only when every REQ has matching evidence and every gate is true.
- `status` → skip dispatch, report from §2 metadata and stop.

Development never writes to `01-vision.md` or `02-business.md`, and never
commits.

## 5. Report — once per event

The phase returns a compact result: `outcome`, changed paths, blockers, and any
text the user must see verbatim (coverage table, failing guards, traceability
chain). Phases do not address the user; you relay that text and add: record
path, development state, the REQs in scope with their status, gate status
(`plan_approval`, `guard_conditions`, `verification_evidence`), and the next
legal action. Always end with the record path (e.g.
`requirements/PCR-0001-invoice-export/`).

## 6. Cost discipline

Phase 1's discipline applies unchanged — sliced reads, edits in place, no echo,
one report, batching, facts before subagents — with the Phase 2 slices:

- **Read set.** An `implement REQ-0nn` reads that REQ's block (from
  `id: REQ-0nn` up to the next `id:`), its `guard_conditions`, and the Guard
  Log. Not the contract whole, not the plan body.
- **Anchors.** `04-plan.md` has fixed `## Guard Log` and `## Evidence Matrix`
  headings, written by req-plan. Locate a table by its heading, never by
  grepping a bare REQ id — that also hits plan sections.
- **Writes.** Guard-log and matrix rows are appended; gate flags are edited in
  place. Never regenerate `03-technical.yaml` or `04-plan.md`.

## Notes

- Commits are manual.
- History is append-only in `04-plan.md` (plan revisions, guard log, evidence
  matrix grow; nothing destructive).
