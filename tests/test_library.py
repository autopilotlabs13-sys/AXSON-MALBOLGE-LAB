"""Program library: loading, metadata, source preservation and path safety."""

import json
from pathlib import Path

import pytest

from malbolge_lab.library import LibraryError, ProgramLibrary


def test_library_lists_genuine_programs(library: ProgramLibrary) -> None:
    assert library.ids() == ["answer_42", "bottles_99", "cat", "copy_scheffer", "hello_cooke"]


def test_source_is_preserved_byte_for_byte(library: ProgramLibrary) -> None:
    for pid in library.ids():
        entry = library.entry(pid)
        on_disk = (library.directory / entry.file).read_bytes().decode("latin-1")
        assert library.source(pid) == on_disk


def test_describe_includes_provenance(library: ProgramLibrary) -> None:
    info = library.describe("hello_cooke")
    assert "gist" in info["provenance"]
    assert info["cases"] == ["no_input"]


def test_unknown_program_id_is_an_error(library: ProgramLibrary) -> None:
    with pytest.raises(LibraryError):
        library.entry("missing")


def test_invalid_index_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "index.json").write_text(json.dumps({
        "schema_version": 1,
        "programs": [{"id": "../evil", "title": "x", "file": "a.mb", "description": "",
                      "provenance": "", "cases": []}],
    }))
    with pytest.raises(LibraryError):
        ProgramLibrary(tmp_path)


def test_path_traversal_in_file_name_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "index.json").write_text(json.dumps({
        "schema_version": 1,
        "programs": [{"id": "ok", "title": "x", "file": "../../etc/passwd", "description": "",
                      "provenance": "", "cases": []}],
    }))
    with pytest.raises(LibraryError):
        ProgramLibrary(tmp_path)


def test_bad_match_mode_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "index.json").write_text(json.dumps({
        "schema_version": 1,
        "programs": [{"id": "p", "title": "x", "file": "p.mb", "description": "",
                      "provenance": "", "cases": [{"name": "c", "expected_output": "",
                      "match": "regex", "expected_status": "halted", "max_steps": 10}]}],
    }))
    with pytest.raises(LibraryError):
        ProgramLibrary(tmp_path)
