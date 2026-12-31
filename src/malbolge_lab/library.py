"""Program library: stores Malbolge sources with metadata and test cases.

Programs live under ``programs/`` as ``*.mb`` files, indexed by
``programs/index.json``. Program ids and file names are validated so that no
caller can read or write outside the library directory.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from malbolge_lab.runtime import PACKAGE_ROOT

LIBRARY_DIR: Path = PACKAGE_ROOT.parent / "programs"
_ID_RE = re.compile(r"^[a-z0-9_]{1,64}$")
_FILE_RE = re.compile(r"^[a-z0-9_]{1,64}\.mb$")
MATCH_MODES = ("exact", "prefix")
STATUSES = ("halted", "step_limit", "output_limit", "fault", "syntax_error", "timeout")


class LibraryError(Exception):
    """Raised for invalid or missing library entries."""


@dataclass(frozen=True)
class ProgramCase:
    name: str
    stdin_text: str
    expected_output: str
    match: str
    expected_status: str
    max_steps: int


@dataclass(frozen=True)
class ProgramEntry:
    id: str
    title: str
    file: str
    description: str
    provenance: str
    cases: tuple[ProgramCase, ...] = field(default_factory=tuple)


def _parse_case(raw: dict[str, Any]) -> ProgramCase:
    match = raw["match"]
    status = raw["expected_status"]
    if match not in MATCH_MODES:
        raise LibraryError(f"unknown match mode {match!r}")
    if status not in STATUSES:
        raise LibraryError(f"unknown expected status {status!r}")
    max_steps = int(raw["max_steps"])
    if not 1 <= max_steps <= 10_000_000:
        raise LibraryError("max_steps must be between 1 and 10,000,000")
    return ProgramCase(
        name=str(raw["name"]),
        stdin_text=str(raw.get("stdin_text", "")),
        expected_output=str(raw["expected_output"]),
        match=match,
        expected_status=status,
        max_steps=max_steps,
    )


class ProgramLibrary:
    """Read-only view over the on-disk program library."""

    def __init__(self, directory: Path = LIBRARY_DIR) -> None:
        self.directory = directory.resolve()
        index_path = self.directory / "index.json"
        if not index_path.is_file():
            raise LibraryError(f"missing index file: {index_path}")
        data = json.loads(index_path.read_text(encoding="utf-8"))
        if data.get("schema_version") != 1:
            raise LibraryError("unsupported library schema_version")
        self._entries: dict[str, ProgramEntry] = {}
        for raw in data["programs"]:
            entry = self._parse_entry(raw)
            if entry.id in self._entries:
                raise LibraryError(f"duplicate program id {entry.id!r}")
            self._entries[entry.id] = entry

    def _parse_entry(self, raw: dict[str, Any]) -> ProgramEntry:
        pid = str(raw["id"])
        if not _ID_RE.fullmatch(pid):
            raise LibraryError(f"invalid program id {pid!r}")
        file_name = str(raw["file"])
        if not _FILE_RE.fullmatch(file_name):
            raise LibraryError(f"invalid program file name {file_name!r}")
        return ProgramEntry(
            id=pid,
            title=str(raw["title"]),
            file=file_name,
            description=str(raw["description"]),
            provenance=str(raw["provenance"]),
            cases=tuple(_parse_case(c) for c in raw.get("cases", [])),
        )

    def ids(self) -> list[str]:
        return sorted(self._entries)

    def entry(self, program_id: str) -> ProgramEntry:
        try:
            return self._entries[program_id]
        except KeyError:
            raise LibraryError(f"unknown program id {program_id!r}") from None

    def source(self, program_id: str) -> str:
        """Return the original source text, byte-for-byte as stored."""
        entry = self.entry(program_id)
        path = (self.directory / entry.file).resolve()
        if path.parent != self.directory or not path.is_file():
            raise LibraryError(f"program file not found inside library: {entry.file}")
        return path.read_text(encoding="latin-1")

    def describe(self, program_id: str) -> dict[str, Any]:
        entry = self.entry(program_id)
        return {
            "id": entry.id,
            "title": entry.title,
            "file": entry.file,
            "description": entry.description,
            "provenance": entry.provenance,
            "cases": [c.name for c in entry.cases],
            "source": self.source(program_id),
        }
