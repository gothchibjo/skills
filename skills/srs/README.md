# srs

The product's living requirements specification: one as-built Markdown document
of every requirement the current product implements, grouped by domain, each row
pointing at the PCR/BR that introduced it and the one that last changed it.

It works on its own, in any product repository. It is also the optional
specification layer of the [requirements pipeline][req-pipeline].

## What it does

The document is a snapshot, not a log. It answers two questions cheaply:

- **"Do we already have this?"** — `find` returns the existing rows, so a new
  request does not start from a blank page.
- **"Why did we build this, and what changed it?"** — each row carries `origin`
  (the first PCR/BR) and `last` (the most recent one). Open the BR and read its
  rationale.

History is `git log -p` on the document; the pipeline's records are the
explanation. Nothing is duplicated inside the document.

```markdown
## Lighting

| id     | requirement                  | origin         | last           |
| :----- | :--------------------------- | :------------- | :------------- |
| SR-017 | Lamp glows blue              | PCR-0002/BR-04 | PCR-0042/BR-01 |
| SR-018 | Lamp turns off on a timer    | PCR-0009/BR-02 |                |

## Non-functional requirements

## Constraints

## Withdrawn

| id     | requirement   | removed by     |
| :----- | :------------ | :------------- |
| SR-003 | CSV export    | PCR-0042/BR-03 |
```

## When to use

- **Standalone.** You have a product and want one current list of its
  requirements. Say `srs: add …`, `srs: change SR-017 …`,
  `srs: retire SR-003 …`, `srs: find export`, `srs: validate`. No pipeline, no
  PCRs, no glossary.
- **Pipeline.** The `req-*` family calls the skill at the end of a frozen
  contract to apply its declared `spec_effects`. You do not invoke it by hand
  there; `req-verification` does, and the `spec_synced` gate holds `complete`
  until the spec reflects the contract.

## Operations

| Operation      | Purpose                                                |
| :------------- | :----------------------------------------------------- |
| `find <words>` | Rows matching the words: id, text, origin, last.       |
| `show <SR>`    | One row, and the pointed-to BR when you ask why.       |
| `add`          | Allocate `SR-###`, append a row in a domain.           |
| `change <SR>`  | Edit the wording in place, update `last`.              |
| `retire <SR>`  | Move the row to `## Withdrawn`, with the removing ref. |
| `validate`     | Structural findings; never rewrites.                   |
| `check`        | The same findings with a failing status; usable in CI. |
| `apply`        | Apply a pipeline effect batch atomically.              |
| `bootstrap`    | Import a provided list or document into the shape.     |

`SR-###` ids are global, zero-padded, allocated by max + 1 and never reused.
`retire` moves the row instead of deleting it, so "did we ever have this?" has
an answer without git archaeology. `supersede` does not exist: without history,
a replacement is either a `change` or a `retire` plus an `add`.

## Where the document lives

In order, the skill stops at the first hit:

1. a path given in the request;
2. `spec:` in the header of `requirements/README.md`;
3. `requirements/spec.md`;
4. `docs/requirements.md`;
5. ask, proposing `docs/requirements.md` when there is no `requirements/`.

The document is plain Markdown and a normal committed part of the product's
description. It is self-sufficient: the skill reads nothing else unless it
follows a pointer.

## Pipeline integration

The integration is opt-in. Without `spec:` in the registry header, the `req-*`
family behaves exactly as before: no `spec_effects`, no gate.

When enabled:

1. **At registration.** `req-register` records `spec:` and adds the conditional
   `spec_synced` gate to `03-technical.yaml`. It may call `find` to hand
   candidate rows, with their `origin`/`last`, to the elicitation phase.
2. **At `technical`.** `req-technical-spec` writes `spec_effects` into the
   frozen contract: one entry per BR, `create | modify | retire | none`, with
   `expect` on changes and a reason on `none`.
3. **At `complete`.** `req-verification` calls `apply`. A mismatched `expect` is
   a conflict and refuses; a clean batch then flips `spec_synced`.

```yaml
spec_effects:
  - br: BR-01
    op: modify
    sr: SR-017
    text: "Lamp glows blue"
    expect: PCR-0002/BR-04
  - br: BR-02
    op: none
    note: "internal refactor, no product behavior"
```

## Design decisions worth knowing

- **As-built, not as-designed.** The document reflects what the current product
  implements. A frozen but unimplemented contract does not enter it; `complete`
  is the update point.
- **One pointer pair, no history.** `origin` and `last` cover both "why was it
  built" and "what changed most recently". Everything older is git and the PCR
  records.
- **No `why` column.** The reason lives in the BR's `rationale`; duplicating it
  in the spec guarantees drift.
- **No domain guessing.** A `create` effect must name an existing area. A new
  domain is a human decision.
- **Optimistic concurrency.** `expect` is the row's current pointer; if another
  PCR changed the row in between, the apply refuses instead of overwriting.
- **The skill never commits and never flips gates.** It writes the document; the
  caller owns the pipeline state.

## Install

```bash
npx skills add gothchibjo/skills --skill srs -a opencode
```

Or the whole repository:

```bash
npx skills add gothchibjo/skills -g -a opencode
```

The `/spec` command wrapper is not installed by the CLI — copy
[command/spec.md][spec-command] by hand. See [docs/installation.md] for the
alternative install methods.

## Troubleshooting

| Symptom                                | Fix                                                                                            |
| :------------------------------------- | :--------------------------------------------------------------------------------------------- |
| The skill cannot find the document     | Pass the path explicitly, or set `spec:` in `requirements/README.md`.                          |
| `add` refuses to pick a domain         | Name the domain; a new `##` section is a decision, not a guess.                                |
| `apply` reports a conflict             | The row's `last` changed after the effect was authored. Re-read the row, then update `expect`. |
| `complete` is refused on `spec_synced` | The effects were not applied cleanly, or a BR has no effect.                                   |
| Old PCR has no `spec_effects`          | Expected for contracts frozen before the spec was enabled; the phase skips it with a warning.  |
| A deleted requirement is gone          | `retire` should have moved it to `## Withdrawn`; git history still has the row.                |

## License

MIT. See [LICENSE].

<!-- refs -->

[req-pipeline]: ../requirements/
[spec-command]: ../../command/spec.md
[docs/installation.md]: ../../docs/installation.md
[LICENSE]: ../../LICENSE
