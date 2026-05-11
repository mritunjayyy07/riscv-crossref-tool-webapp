from pathlib import Path

import pytest

from riscv_crossref import (
    normalize_json_extension,
    normalize_manual_extension,
    group_by_extension,
    find_multi_extension_instructions,
    cross_reference,
    build_extension_mapping,
    extract_manual_extensions,
)

def test_normalize_json_extension():
    assert normalize_json_extension("rv64_zba") == "zba"
    assert normalize_json_extension("rv_i") == "i"
    assert normalize_json_extension("RV32_M") == "m"
    assert normalize_json_extension("rv32_c_f") == "c_f"


def test_normalize_manual_extension():
    assert normalize_manual_extension("Zba") == "zba"
    assert normalize_manual_extension("M") == "m"
    assert normalize_manual_extension("sv39") == "sv39"
    assert normalize_manual_extension("ZICSR") == "zicsr"   


def test_group_by_extension():
    instructions = {
        "add": {"extension": ["rv_i"]},
        "mul": {"extension": ["rv_m"]},
        "c.add": {"extension": ["rv32_c"]},
    }

    grouped = group_by_extension(instructions)

    assert grouped["i"] == ["add"]
    assert grouped["m"] == ["mul"]
    assert grouped["c"] == ["c.add"]


def test_group_by_extension_multiple():
    instructions = {
        "instr1": {"extension": ["rv_i", "rv_m"]},
    }

    grouped = group_by_extension(instructions)

    assert grouped["i"] == ["instr1"]
    assert grouped["m"] == ["instr1"]


def test_find_multi_extension_instructions():
    instructions = {
        "add": {"extension": ["rv_i"]},
        "combo": {"extension": ["rv_i", "rv_m"]},
    }

    result = find_multi_extension_instructions(instructions)

    assert "combo" in result
    assert result["combo"] == ["rv_i", "rv_m"]
    assert "add" not in result


def test_build_extension_mapping():
    ext_groups = {
        "i": ["add"],
        "m": ["mul"],
    }

    result = build_extension_mapping(ext_groups)
    assert result == {"i", "m"}


def test_cross_reference():
    json_exts = {"i", "m", "zba"}
    manual_exts = {"i", "m", "a"}

    result = cross_reference(json_exts, manual_exts)

    assert result["matched"] == {"i", "m"}
    assert result["json_only"] == {"zba"}
    assert result["manual_only"] == {"a"}


def test_extract_manual_extensions(tmp_path):
    adoc = tmp_path / "sample.adoc"

    adoc.write_text(
        """\
    ext:Zba[]
    extlink:M[]
    ext:zicsr[] 

    === Zicsr: Extension for CSR Instructions

    === "I" Extension

    RV64IMAFD

    | Column | Description
    | ext:zba[] | Bit manipulation
    """,
        encoding="utf-8",
    )

    result = extract_manual_extensions(tmp_path)

    expected = {"zba", "m", "zicsr", "i", "a", "f", "d"}

    assert result == expected
    

def test_extract_manual_extensions_no_matches(tmp_path):
    adoc = tmp_path / "empty.adoc"
    adoc.write_text("Just some normal text with no extensions mentioned.")

    result = extract_manual_extensions(tmp_path)
    assert result == set()


def test_extract_manual_extensions_multiple_files(tmp_path):
    (tmp_path / "file1.adoc").write_text("ext:Zbb[]  RV32IM")
    (tmp_path / "file2.adoc").write_text("=== Zbc: Extension for ...")

    result = extract_manual_extensions(tmp_path)

    assert result == {"zbb", "i", "m", "zbc"}