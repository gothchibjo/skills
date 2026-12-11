# req-elicitation

Phase 2 of [req-workflow]: interview the customer until the frontier is empty,
then author the business requirements document.

**Not directly invocable.** The frontmatter sets
`disable-model-invocation: true` — loaded only through the state machine.

## What it does

It runs the [grilling] method against the vision: a design-tree interview where
every decision branches into the decisions hanging off it. The **frontier** is
the set of questions whose prerequisites are settled. The whole frontier is
asked in one round — numbered, each with a recommended answer — then it waits.

```markdown
### CL-7 (awaiting) — 2026-03-14

> Q1 — **Retention**: how long do audit records live? ➡️ 3 years
> Q2 — **Export**: can the client export the report as CSV? ➡️ no
```

When your answers arrive they are appended under that entry and the marker flips
to `(answered)`, then the next round is asked. Nothing is dropped silently:
ambiguity, contradiction and missing detail all become questions.

Once the frontier is empty it stops asking and authors `02-business.md`: Context
& Goals, Stakeholders for This Change, Terms Used in This PCR, **Assumptions
Ledger**, Non-Goals, and the atomic BRs sorted `must` → `should` → `could`, each
traced to `[V §x]` and `[CL-n]` and linked to exactly one `PRD-<nnn>`.

Before the BR can move to `br_review`, [req-prd] analyses the impact on the
product baseline. It returns a proposed PRD for every BR, the current text of
each affected requirement and any conflict with another PCR. Conflicts become
questions. Once the mapping is clean, [req-prd] writes one mutable draft
version per BR; the draft never replaces the current product requirement.

Terms are maintained in two places on purpose. `requirements/glossary.md` is the
project-wide canon: new terms are appended there with stable `G-<nnn>` ids, and
existing ones are referenced by id. A term found only in a read-only
`glossary_ref:` is copied into the canon on first use. The PCR keeps a snapshot
of the definitions it uses — the copy is the seal, so later canon edits cannot
change a frozen contract.

Business domains are a flat project registry in `requirements/domains.md`:
`DOM-<nnn>`, term, definition, source and status. A BR's optional `domain` line
is filled only from an `active` row. A single fitting domain is assigned
automatically; several candidates are recorded in the Clarification Log; no fit
or an open choice leaves the field out. A project representative confirms a
domain's name and boundaries, and the file appears on the first confirmed row.

Stakeholders follow the same split without the seal.
`requirements/stakeholders.md` is the project roster (`S-<nnn>`: actor, role,
type, authority, status); the PCR records only the actors this change concerns,
what each wants and whether they support, are neutral or block. Identity is
never re-described per PCR.

## Design decisions worth knowing

- **Facts are the agent's job, decisions are yours.** Anything discoverable from
  the filesystem, tools or a sub-agent is looked up, never asked. Judgement
  calls and domain knowledge are put to you, and they wait for your answer.
- **The Clarification Log is append-only.** A `continue` re-poses the questions
  of the last `(awaiting)` entry and resumes exactly there — it does not restart
  the interview.
- **Relayed and verbatim are kept apart.** Your own words are recorded as
  `> CUSTOMER (relay): …`; an exact customer quote is `> VENDOR (verbatim): …`
  and is never edited. That distinction is what keeps the record honest about
  what was actually said.
- **Our wording, not the customer's.** BRs are rewritten into one unambiguous
  atomic concern each, then cross-checked for internal contradictions. A
  contradiction is resolved by asking or marked unresolved — never quietly
  dropped.
- **Atomicity is testable.** One BR names one observable outcome or rule; its
  acceptance criteria all verify that outcome. Anything independently
  acceptable, rejectable, prioritizable or changeable is split. UI/API/storage
  differences stay in one BR; independent prerequisites become a separate BR
  with `depends on`.
- **Every BR has one product requirement.** The BR carries exactly one
  `- prd: PRD-NNN` line. The PRD history records whether the requirement was
  created, changed, removed or reinstated; the BR does not repeat the operation.
- **No-op BRs do not exist.** A BR that only confirms existing behaviour is not
  a business requirement. A PCR with no product effect is technical work.
- **Non-functional requirements are asked about explicitly.** If the PCR has no
  functional change but carries a non-functional system requirement, the skill
  asks whether it belongs in the product baseline. It is never dropped silently.
- **"Enough for now" still produces a document.** With a non-empty frontier, the
  missing items move into the Assumptions Ledger as `(unresolved)` and the BR is
  authored anyway.
- **Every BR cites a source.** Anything unsourced is either given one, turned
  into a question, or listed in the Assumptions Ledger.
- **A term is never redefined silently.** Same term or alias with a different
  meaning is a contradiction: it becomes a question, then an `(unresolved)`
  ledger entry, and that entry blocks freeze. Reshaping a definition requires
  your explicit answer; the canon is append-only and old rows only change
  `status` (`superseded-by G-<nnn>`).
- **A domain is assigned from the registry, never invented.** One active row
  matches a BR's rule or outcome; ambiguity is a logged decision, and an
  unknown, inactive or superseded domain is an error rather than a new row.
- **Stakeholder identity is asked, not inferred.** Role, type and authority are
  decisions, so they become questions. The registry row is immutable apart from
  `status`: a changed role appends a new `S-<nnn>` and supersedes the old row; a
  departure is `inactive`, never a deletion.

## Install

Not installed on its own; it ships with the requirements pipeline. It inlines
the interview method of [grilling] instead of loading that skill, so nothing
else needs to be installed with the family.

```bash
npx skills add gothchibjo/skills -g -a opencode
```

See [docs/installation.md] for alternative installation methods.

## Troubleshooting

| Symptom                                      | Fix                                                                                         |
| :------------------------------------------- | :------------------------------------------------------------------------------------------ |
| It asks a question you can look up           | Say so — the skill is told facts are its job, and it will dispatch a sub-agent.             |
| It stopped with `(awaiting)` entries         | Send the answers; the next round resumes from there.                                        |
| BR is marked `proposed`, not approved        | Expected. Approval is your explicit action, never inferred.                                 |
| An `(unresolved)` item blocks freeze         | Resolve it in the Assumptions Ledger, or accept that freeze will refuse.                    |
| It stopped on a term you thought was defined | The canon defines it differently. Answer the question; the definition is never overwritten. |
| The requester is missing from the slice      | It must appear there. Add the row; the requester is never implied.                          |
| A BR has no `domain`                         | Expected when no active domain fits or the choice is open; the field is optional.           |
| A BR has no `prd`                            | The BR is not a business requirement. Either link it to one PRD or return `no-business-requirements`. |
| A PRD conflict is reported                   | Resolve it as a question: merge, withdraw the competing draft or sequence the PCRs.         |

## License

MIT. See [LICENSE].

<!-- refs -->

[req-workflow]: ../req-workflow/
[req-prd]: ../req-prd/
[grilling]: ../../grilling/
[docs/installation.md]: ../../../docs/installation.md
[LICENSE]: ../../../LICENSE
