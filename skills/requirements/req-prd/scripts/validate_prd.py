#!/usr/bin/env python3
"""Validate requirements/prd.md against the PCR business requirements.

The registry is Markdown by design. This check is intentionally structural:
it verifies ids, version rows, status/decision combinations, BR links and the
current-version pointer. It does not judge whether the wording is correct.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path


SECTION_RE = re.compile(r"^## (PRD-\d{3}) — (.+)$", re.MULTILINE)
BR_HEADING_RE = re.compile(r"^### (BR-\d+) — (.+)$", re.MULTILINE)
PRD_LINK_RE = re.compile(r"^- prd:\s*(PRD-\d{3})\s*$", re.MULTILINE)
VERSION_RE = re.compile(r"^v(\d+)$")
SOURCE_RE = re.compile(r"^(PCR-\d{4})/(BR-\d+)$")
DOMAIN_RE = re.compile(r"^(.+?)\s*\((DOM-\d{3})\)$")

STATUSES = {
    "draft",
    "approved",
    "partially implemented",
    "implemented",
    "rejected",
}
DECISIONS = {"pending", "approved", "cancelled"}
EVENTS = {"created", "changed", "removed", "reinstated"}


@dataclass
class Version:
    number: int
    label: str
    date: dt.date
    source_pcr: str
    source_br: str
    status: str
    decision: str
    event: str
    note: str
    line: int


@dataclass
class Prd:
    prd_id: str
    title: str
    line: int
    body: str
    status: str = ""
    domain: str = ""
    current_version: str = ""
    versions: list[Version] = field(default_factory=list)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def split_sections(text: str) -> list[Prd]:
    matches = list(SECTION_RE.finditer(text))
    prds: list[Prd] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[match.end() : end]
        prds.append(Prd(match.group(1), match.group(2).strip(), match.start(), body))
    return prds


def parse_fields(body: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for raw in body.splitlines():
        if raw.startswith("### "):
            break
        match = re.match(r"^- ([a-z ]+):\s*(.*)$", raw)
        if match:
            fields[match.group(1).strip()] = match.group(2).strip()
    return fields


def extract_current_text(body: str) -> str:
    match = re.search(
        r"^### Current requirement\s*$\n(?P<text>.*?)(?=^### |\Z)",
        body,
        flags=re.MULTILINE | re.DOTALL,
    )
    if not match:
        return ""
    return match.group("text").strip()


def parse_versions(prd: Prd, errors: list[str]) -> None:
    match = re.search(
        r"^### Version history\s*$\n(?P<table>.*?)(?=^### |\Z)",
        prd.body,
        flags=re.MULTILINE | re.DOTALL,
    )
    if not match:
        errors.append(f"{prd.prd_id}: missing Version history table")
        return

    table = match.group("table")
    for line_no, raw in enumerate(table.splitlines(), start=1):
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not cells or cells[0].lower() == "version":
            continue
        if all(set(cell) <= set("-: ") for cell in cells):
            continue
        if len(cells) != 7:
            errors.append(
                f"{prd.prd_id}: version row has {len(cells)} columns, expected 7: {line}"
            )
            continue
        version, date_text, source, status, decision, event, note = cells[:7]
        version_match = VERSION_RE.match(version)
        if not version_match:
            errors.append(f"{prd.prd_id}: invalid version {version!r}: {line}")
            continue
        try:
            parsed_date = dt.date.fromisoformat(date_text)
        except ValueError:
            errors.append(f"{prd.prd_id}: invalid date {date_text!r} in {version}")
            continue
        source_match = SOURCE_RE.match(source)
        if not source_match:
            errors.append(f"{prd.prd_id}: invalid source {source!r} in {version}")
            continue
        if status not in STATUSES:
            errors.append(f"{prd.prd_id}: invalid status {status!r} in {version}")
        if decision not in DECISIONS:
            errors.append(f"{prd.prd_id}: invalid decision {decision!r} in {version}")
        if event not in EVENTS:
            errors.append(f"{prd.prd_id}: invalid event {event!r} in {version}")
        prd.versions.append(
            Version(
                int(version_match.group(1)),
                version,
                parsed_date,
                source_match.group(1),
                source_match.group(2),
                status,
                decision,
                event,
                note,
                line_no,
            )
        )


def check_prd(prd: Prd, errors: list[str]) -> None:
    parse_versions(prd, errors)
    fields = parse_fields(prd.body)
    prd.status = fields.get("status", "")
    prd.domain = fields.get("domain", "")
    prd.current_version = fields.get("current version", "")

    if prd.status not in STATUSES:
        errors.append(f"{prd.prd_id}: invalid or missing status {prd.status!r}")
    if not prd.current_version:
        errors.append(f"{prd.prd_id}: missing current version")

    if not prd.versions:
        errors.append(f"{prd.prd_id}: no version rows")
        return
    drafts = [version for version in prd.versions if version.status == "draft"]
    if len(drafts) > 1:
        errors.append(f"{prd.prd_id}: more than one draft version")

    prd.versions.sort(key=lambda version: version.number)
    expected = list(range(1, len(prd.versions) + 1))
    actual = [version.number for version in prd.versions]
    if actual != expected:
        errors.append(f"{prd.prd_id}: versions must be v1..vN, got {actual}")

    previous_date: dt.date | None = None
    for version in prd.versions:
        if previous_date and version.date < previous_date:
            errors.append(
                f"{prd.prd_id}: {version.label} date goes backwards "
                f"({version.date} after {previous_date})"
            )
        previous_date = version.date

        if version.status == "draft" and version.decision != "pending":
            errors.append(f"{prd.prd_id}: {version.label} is draft without pending decision")
        if version.decision == "pending" and version.status != "draft":
            errors.append(f"{prd.prd_id}: {version.label} has pending decision but is not draft")
        if version.decision == "cancelled" and version.status != "rejected":
            errors.append(f"{prd.prd_id}: {version.label} is cancelled but not rejected")

    effective = [version for version in prd.versions if version.decision == "approved"]
    expected_current = (
        effective[-1].label
        if effective
        else prd.versions[-1].label
    )
    expected_status = (
        effective[-1].status
        if effective
        else ("draft" if any(v.status == "draft" for v in prd.versions) else "rejected")
    )
    if prd.current_version != expected_current:
        errors.append(
            f"{prd.prd_id}: current version is {prd.current_version!r}, "
            f"expected {expected_current!r}"
        )
    if prd.status != expected_status:
        errors.append(
            f"{prd.prd_id}: main status is {prd.status!r}, "
            f"expected {expected_status!r} from the latest effective version"
        )

    if not extract_current_text(prd.body):
        errors.append(f"{prd.prd_id}: Current requirement is empty")


def parse_br_links(requirements: Path, errors: list[str]) -> dict[tuple[str, str], str]:
    links: dict[tuple[str, str], str] = {}
    for pcr_dir in sorted(requirements.glob("PCR-*-*")):
        business = pcr_dir / "02-business.md"
        if not business.exists():
            continue
        text = read(business)
        pcr_match = re.match(r"^(PCR-\d{4})-", pcr_dir.name)
        if not pcr_match:
            errors.append(f"{pcr_dir.name}: invalid PCR directory name")
            continue
        pcr = pcr_match.group(1)
        matches = list(BR_HEADING_RE.finditer(text))
        for index, match in enumerate(matches):
            br = match.group(1)
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            block = text[match.end() : end]
            found = PRD_LINK_RE.findall(block)
            key = (pcr, br)
            if len(found) != 1:
                errors.append(f"{pcr}/{br}: expected exactly one '- prd: PRD-NNN', got {len(found)}")
                continue
            links[key] = found[0]
    return links


def parse_domains(requirements: Path, errors: list[str]) -> set[str]:
    path = requirements / "domains.md"
    if not path.exists():
        return set()
    active: set[str] = set()
    for raw in read(path).splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not cells or cells[0].lower() in {"id", "---"}:
            continue
        if len(cells) >= 5 and cells[0].startswith("DOM-") and cells[4] == "active":
            active.add(cells[0])
    return active


def check_domains(prds: list[Prd], requirements: Path, errors: list[str]) -> None:
    active = parse_domains(requirements, errors)
    for prd in prds:
        if not prd.domain:
            continue
        match = DOMAIN_RE.match(prd.domain)
        if not match:
            errors.append(f"{prd.prd_id}: invalid domain {prd.domain!r}")
            continue
        if match.group(2) not in active:
            errors.append(f"{prd.prd_id}: domain {match.group(2)} is not active")


def check_links(
    prds: list[Prd],
    links: dict[tuple[str, str], str],
    errors: list[str],
) -> None:
    prd_ids = {prd.prd_id for prd in prds}
    rows: dict[tuple[str, str], list[Version]] = {}
    owner: dict[tuple[str, str], str] = {}
    for prd in prds:
        for version in prd.versions:
            key = (version.source_pcr, version.source_br)
            rows.setdefault(key, []).append(version)
            owner[key] = prd.prd_id

    for key, versions in rows.items():
        if len(versions) != 1:
            errors.append(f"{key[0]}/{key[1]}: appears in {len(versions)} PRD versions")
        if key not in links:
            errors.append(f"{key[0]}/{key[1]}: version source BR does not exist")
            continue
        linked = links[key]
        if linked not in prd_ids:
            errors.append(f"{key[0]}/{key[1]}: links to missing {linked}")
            continue
        for version in versions:
            if owner[key] != linked:
                errors.append(
                    f"{key[0]}/{key[1]}: BR links to {linked}, "
                    f"but the version is under {owner[key]}"
                )

    for key, linked in links.items():
        if key not in rows:
            errors.append(f"{key[0]}/{key[1]}: BR links to {linked} but has no PRD version")
        if linked not in prd_ids:
            errors.append(f"{key[0]}/{key[1]}: links to missing {linked}")


def check_concurrency(prds: list[Prd], errors: list[str]) -> None:
    for prd in prds:
        open_versions = [
            version
            for version in prd.versions
            if version.status in {"draft", "approved", "partially implemented"}
            and version.decision in {"pending", "approved"}
        ]
        pcr_ids = {version.source_pcr for version in open_versions}
        if len(pcr_ids) > 1:
            errors.append(
                f"{prd.prd_id}: concurrent open versions from {', '.join(sorted(pcr_ids))}"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=None, help="project root (default: git root or cwd)")
    parser.add_argument("--prd", default=None, help="path to prd.md")
    args = parser.parse_args()

    if args.root:
        root = Path(args.root).resolve()
    else:
        root = Path.cwd()
    requirements = root / "requirements"
    prd_path = Path(args.prd).resolve() if args.prd else requirements / "prd.md"
    if not prd_path.exists():
        print(f"{prd_path}: not found", file=sys.stderr)
        return 1

    errors: list[str] = []
    prds = split_sections(read(prd_path))
    if not prds:
        errors.append("prd.md: no PRD sections")

    seen: set[str] = set()
    for prd in prds:
        if prd.prd_id in seen:
            errors.append(f"{prd.prd_id}: duplicate section")
        seen.add(prd.prd_id)
        check_prd(prd, errors)

    links = parse_br_links(requirements, errors)
    check_domains(prds, requirements, errors)
    check_links(prds, links, errors)
    check_concurrency(prds, errors)

    errors = list(dict.fromkeys(errors))
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print(f"prd.md: ok ({len(prds)} PRDs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
