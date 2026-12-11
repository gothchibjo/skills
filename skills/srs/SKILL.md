---
name: srs
description:
  "Maintain the product's living requirements specification: one as-built
  document listing every requirement the current product implements, grouped by
  domain, each row pointing at the PCR/BR that introduced it and the one that
  last changed it. Use it standalone to add, change, retire, find and validate
  requirements, or let the req-* pipeline apply a frozen contract's spec
  effects. Works without the pipeline."
metadata:
  protected: "true"
  copyright: "© 2026 github.com/gothchibjo"
---

# Living requirements specification

The product's current requirements live in one document. It is a snapshot, not a
log: it lists only what the current product implements, grouped by domain, and
each row points at the PCR/BR that introduced it and the one that last changed
it. Git is the history; the pointers are the route back to the reason.

Two modes, no hard dependency between them:

- **Standalone (default).** Add, change, retire, find, validate and bootstrap
  requirements in any product repository, with or without a requirements
  pipeline.
- **Pipeline.** When the `req-*` family calls it at the end of a frozen
  contract, apply that contract's declared `spec_effects` and report coverage.
  The caller owns the gate.

Nothing here requires PCRs, a glossary, a registry or YAML. When they exist,
they are used; when they do not, the skill still works.

## 1. Resolve the document

In order, stop at the first hit:

1. a path in the request;
2. the `spec:` key in the header of `requirements/README.md`, relative to the
   repo root;
3. `requirements/spec.md`;
4. `docs/requirements.md`;
5. ask, and propose `docs/requirements.md` when the project has no
   `requirements/`.

Create the file on the first write, with the front matter and the headings
below. Never create an empty file just to reserve the path.

```yaml
---
title: <Product> — Requirements
format: 1
---
```

`format` lets a later schema change be detected; it is not a licence to rewrite
the document.

## 2. Document shape

One file. `##` per domain; optional `###` sub-domain; after the domains, two
fixed sections, `## Non-functional requirements` and `## Constraints`; last,
`## Withdrawn`. One id space for the whole document: `SR-###`, zero-padded to
three, allocated by max + 1 and never reused.

```bash
grep -o 'SR-[0-9]*' <spec> | grep -o '[0-9]*' | sort -n | tail -1
```

An active table:

```markdown
| id     | requirement                  | origin         | last           |
| :----- | :--------------------------- | :------------- | :------------- |
| SR-017 | Lamp glows blue              | PCR-0002/BR-04 | PCR-0042/BR-01 |
| SR-018 | Lamp turns off on a timer    | PCR-0009/BR-02 |                |
```

- `requirement` — one atomic, testable sentence in the product's language.
- `origin` — the PCR/BR that first introduced it, or another opaque ref when the
  document was bootstrapped.
- `last` — the PCR/BR that last changed it; empty when it equals `origin`.
- No status column, no priority, no acceptance criteria, no `why`, no terms.
  Those belong to the BR.

The withdrawn table:

```markdown
| id     | requirement   | removed by     |
| :----- | :------------ | :------------- |
| SR-003 | CSV export    | PCR-0042/BR-03 |
```

Retiring a requirement moves its row here, one line; the id is never reused.

## 3. Operations

Read the smallest span that answers the request: grep for a row or a domain,
never the whole document for a one-row question. One write per operation, no
echo, one report.

| Operation      | Does                                                               |
| :------------- | :----------------------------------------------------------------- |
| `find <words>` | Grep for the words, return matching rows (id, text, origin, last). |
| `show <SR>`    | Read that row; follow `origin`/`last` only if the user asks why.   |
| `add`          | Allocate an id, append a row to the named domain.                  |
| `change <SR>`  | Edit the row in place, set `last`.                                 |
| `retire <SR>`  | Move the row to `## Withdrawn`, set `removed by`.                  |
| `validate`     | Structural findings only; never rewrites.                          |
| `check`        | `validate` with a non-zero status; suitable for CI. Never writes.  |
| `apply`        | Apply a pipeline effect batch atomically (see §5).                 |
| `bootstrap`    | Import a provided list or document into the shape.                 |

- `find` is the lookup the pipeline uses for context: return ids and pointers
  only, not a dump of the document.- `show` follows a pointer by reading the one
  BR block (`description`, `rationale`), not the whole PCR. This is what answers
  "why did we build this at all?".
- `add` searches first. If a row already covers the behavior, ask whether to
  `change` it instead of adding a near-duplicate. Ask which domain when the
  request does not name an existing one; never invent a section silently.
- `change` never renumbers and never touches other rows. If the new `last` would
  equal `origin`, leave it empty.
- `retire` confirms the id exists before moving it. A missing id is an error,
  not a new row.
- `bootstrap` proposes domains and ids and asks before writing. It imports what
  it is given; it never infers requirements from code.

### Validate and check

`validate` reports, and does not fix:

- duplicate or malformed ids, or a wrong column count;
- a `last` that repeats `origin` instead of staying empty;
- an id that appears both in an active table and in `## Withdrawn`;
- a `PCR-NNNN` ref with no matching directory under `requirements/`, when that
  folder exists. Other refs are opaque and are not resolved.

`check` is the same findings with a failing status. For CI, keep it structural;
the semantic review stays with the agent.

## 4. Invariants

- **One document, current slice.** No versions, changelog, or change history
  inside it. History is `git log -p <spec>`.
- **Edit in place.** Ids are stable and opaque; retire means move to
  `## Withdrawn`, never delete silently.
- **`origin` and `last` are pointers, not prose.** Under the pipeline they are
  `PCR-NNNN/BR-NN`; standalone they are any stable ref (ticket, ADR, commit,
  date). The last one is authoritative for the current wording.
- **Self-sufficient.** The skill reads nothing outside the document unless it
  follows a pointer the user asked about.
- **Never commits.** It writes files; committing is a human decision.
- **Language follows the product.** Use the pipeline's `artifact_language` when
  given. Never rewrite a raw customer quote.

## 5. Pipeline mode

The `req-*` family calls this skill with a frozen contract's `spec_effects` (a
top-level key in `03-technical.yaml`). The same schema works for an explicit
effect list from a human:

```yaml
spec_effects:
  - br: BR-01
    op: modify # create | modify | retire | none
    sr: SR-017 # modify/retire
    area: Lighting # create
    text: "Lamp glows blue" # create/modify
    expect: PCR-0002/BR-04 # modify/retire: the row's current pointer
    note: "internal refactor only" # none: required reason
```

Each entry carries only the keys its `op` needs.

Apply rules:

- `create`: append in `area`, `origin` = `last` = the contract's `PCR/BR`. If
  the area does not exist, refuse and ask; do not create a domain by guessing.
- `modify`: the row must exist and its current pointer (the non-empty one of
  `last` / `origin`) must equal `expect`. Otherwise refuse with the conflict —
  another PCR changed the row. Update the text and set `last` to this `PCR/BR`,
  empty if it equals `origin`.
- `retire`: the row must exist and satisfy `expect`; move it to `## Withdrawn`
  with this `PCR/BR`.
- `none`: no document change; `note` is mandatory.
- Every BR should have at least one effect. If the caller passes the BR id list,
  report any BR with no effect; never invent the missing one.

Validate the whole batch first, then write once. A partial apply is a bug. This
skill does not flip gates, does not edit `03-technical.yaml`, and does not
decide policy: it returns `applied`, `conflict` or `invalid`, and the caller
(`req-verification`) flips `spec_synced`.

## 6. Standalone quickstart

```text
srs: add "Lamp glows green" to domain Lighting, ref JIRA-123
srs: find export
srs: show SR-017
srs: change SR-017 to "Lamp glows blue", ref ADR-004
srs: retire SR-003, removed by ADR-005
srs: validate
srs: check
```

## 7. Non-goals

- Not a traceability matrix or DOORS: no attributes, versions, priorities.
- Not a replacement for `03-technical.yaml`: that is the per-PCR change
  contract; this is the cumulative current state.
- No legacy archaeology from code; `bootstrap` imports what is given.
- No enforcement outside the pipeline. `check` is available for CI, but the
  skill cannot see changes it was not told about.

## Relationship with the requirements pipeline

- `req-register` resolves `spec:` and may call `find` for candidate context.
- `req-technical-spec` authors `spec_effects` in the frozen contract.
- `req-verification` calls `apply` at `complete`, then flips `spec_synced`.
- Without `spec:` in the registry header, the pipeline behaves exactly as
  before.
