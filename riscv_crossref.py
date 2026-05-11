import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from itertools import combinations


# path is relative to this repo!!
BASE_DIR = Path(__file__).resolve().parent
JSON_PATH = BASE_DIR / "instr_dict.json"
MANUAL_SRC = BASE_DIR / "riscv-isa-manual" / "src"


def normalize_json_extension(ext: str) -> str:
    """Convert 'rv64_zba' to 'zba', and 'rv_i' to 'i'.
    steps:
      - Strip leading 'rv' or 'rv32' or 'rv64' prefix (case-insensitive).
      - Strip optional leading underscore.
      - Lower-case the result.
      - Composite tags like 'rv32_c_f' become 'c_f'
    """
    e = ext.strip()
    e = re.sub(r"^(rv32|rv64|rv)[_\.]?", "", e, flags=re.IGNORECASE)
    e = e.strip("_")
    return e.lower()


def normalize_manual_extension(name: str) -> str:
    """Normalise an extension name found in the manual to a canonical form.

    The manual uses names like 'Zba', 'Zicsr', 'M', 'sv39', 'ssctr', etc.
    We lower-case them so they can be compared with the JSON-side names.
    """
    return name.strip().lower()


def load_instructions(path: Path) -> dict:
    """Load the instruction dictionary JSON file."""
    with open(path, "r") as f:
        return json.load(f)


def group_by_extension(instructions: dict) -> dict:
    """
    Group instructions by their (normalised) extension tag(s).

    Returns:
        {ext_name: [mnemonic, ...]}
    """
    groups: dict[str, list[str]] = defaultdict(list)

    for mnemonic, info in instructions.items():
        for raw_ext in info.get("extension", []):
            norm = normalize_json_extension(raw_ext)
            groups[norm].append(mnemonic)

    return dict(groups)

def find_multi_extension_instructions(instructions: dict) -> dict:
    """Return instructions that belong to more than one extension.

    Returns {mnemonic: [raw_ext, ...]}
    """
    result = {}
    for mnemonic, info in instructions.items():
        exts = info.get("extension", [])
        if len(exts) > 1:
            result[mnemonic] = exts
    return result


def print_tier1_summary(ext_groups: dict, multi_ext: dict):
    """Print the Tier 1 summary table."""
    print("=" * 70)
    print("TIER 1 — INSTRUCTION SET PARSING SUMMARY")
    print("=" * 70)
    print()

    # Summary table sorted by extension name
    print(f"{'Extension':<20} | {'Count':>6} | Example Mnemonic")
    print("-" * 70)
    for ext in sorted(ext_groups.keys()):
        mnemonics = ext_groups[ext]
        example = mnemonics[0].upper()
        print(f"  {ext:<18} | {len(mnemonics):>6} | e.g. {example}")
    print()

    total_instructions = sum(len(v) for v in ext_groups.values())
    print(f"Total unique extension tags : {len(ext_groups)}")
    print(f"Total instruction entries   : {total_instructions}")
    print()

    # Multi-extension instructions
    if multi_ext:
        print(f"Instructions belonging to MORE THAN ONE extension ({len(multi_ext)}):")
        print("-" * 70)
        for mnemonic in sorted(multi_ext.keys()):
            exts = [normalize_json_extension(e) for e in multi_ext[mnemonic]]
            print(f"  {mnemonic.upper():<20} -> {', '.join(exts)}")
    else:
        print("No instructions belong to more than one extension.")
    print()



def collect_adoc_files(src_dir: Path) -> list[Path]:
    """Recursively finding all .adoc files under src_dir."""
    return sorted(src_dir.rglob("*.adoc"))


def extract_manual_extensions(src_dir: Path) -> set[str]:
    """Extract extension names referenced in AsciiDoc source files.

    Uses two reliable patterns:
      1. ext:<name>[] and extlink:<name>[] macros (authoritative cross-refs)
      2. Section headings like "=== Zba: Extension for ..."
      3. RV32/RV64 ISA name suffixes (e.g. RV64IMAFD → I, M, A, F, D)
      4. Table cells with |ext:xxx[] patterns
    """
    extensions: set[str] = set()

    pat_ext_macro = re.compile(r"(?:ext|extlink):([A-Za-z0-9_]+)\s*\[")
    pat_section_ext = re.compile(
        r'^={2,}\s+"?([A-Za-z][A-Za-z0-9]*)"?\s*:(?:\s*Extension|\s+Extension)',
        re.MULTILINE,
    )
    pat_section_ext2 = re.compile(
        r'^={2,}\s+"([A-Z])"\s+Extension',
        re.MULTILINE,
    )
    pat_rv_isa = re.compile(r"\bRV(?:32|64)([A-Z]+(?:_[A-Za-z0-9]+)*)\b")
    pat_table_ext = re.compile(r"\|\s*ext:([A-Za-z0-9_]+)\s*\[")

    adoc_files = collect_adoc_files(src_dir)
    for fpath in adoc_files:
        try:
            text = fpath.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue

        for m in pat_ext_macro.finditer(text):
            extensions.add(normalize_manual_extension(m.group(1)))

        for m in pat_section_ext.finditer(text):
            extensions.add(normalize_manual_extension(m.group(1)))

        for m in pat_section_ext2.finditer(text):
            extensions.add(normalize_manual_extension(m.group(1)))

        for m in pat_rv_isa.finditer(text):
            suffix = m.group(1)
            for part in suffix.split("_"):
                if part.isalpha():
                    for ch in part:
                        extensions.add(ch.lower())
                elif part:
                    extensions.add(part.lower())

        for m in pat_table_ext.finditer(text):
            extensions.add(normalize_manual_extension(m.group(1)))

    return extensions


def build_extension_mapping(ext_groups: dict) -> set[str]:
    """Build the set of canonical extension names from JSON groups."""
    return set(ext_groups.keys())


def cross_reference(json_exts: set[str], manual_exts: set[str]) -> dict:
    """Compare extension sets from JSON and manual sources.

    Returns dict with keys: matched, json_only, manual_only.
    """
    matched = json_exts & manual_exts
    json_only = json_exts - manual_exts
    manual_only = manual_exts - json_exts
    return {
        "matched": matched,
        "json_only": json_only,
        "manual_only": manual_only,
    }


def print_tier2_summary(result: dict):
    """Print the Tier 2 cross-reference report."""
    print("=" * 70)
    print("TIER 2 — CROSS-REFERENCE WITH ISA MANUAL")
    print("=" * 70)
    print()

    matched = sorted(result["matched"])
    json_only = sorted(result["json_only"])
    manual_only = sorted(result["manual_only"])

    print(f"Matched            : {len(matched)}")
    print(f"In JSON only       : {len(json_only)}")
    print(f"In manual only     : {len(manual_only)}")
    print()
    print(
        f"Summary: {len(matched)} matched, "
        f"{len(json_only)} in JSON only, "
        f"{len(manual_only)} in manual only"
    )
    print()

    if json_only:
        print("Extensions in instr_dict.json but NOT in ISA manual:")
        print("-" * 70)
        for ext in json_only:
            print(f"  - {ext}")
        print()

    if manual_only:
        print("Extensions in ISA manual but NOT in instr_dict.json:")
        print("-" * 70)
        for ext in manual_only:
            print(f"  - {ext}")
        print()




def build_shared_instruction_graph(instructions: dict):
    """
    Build graph of extensions sharing instructions.

    Returns:
        {
            ('zba', 'zbb'): ['instr1', 'instr2'],
            ('zbb', 'zbc'): ['instr3']
        }
    """

    graph = defaultdict(list)

    for mnemonic, info in instructions.items():

        exts = [
            normalize_json_extension(e)
            for e in info.get("extension", [])
        ]

        # only shared instructions matter
        if len(exts) > 1:

            # all extension pairs
            for a, b in combinations(sorted(exts), 2):

                graph[(a, b)].append(mnemonic)

    return graph
def print_shared_graph(graph):
    print("=" * 70)
    print("TIER 3 — SHARED INSTRUCTION GRAPH")
    print("=" * 70)
    print()

    for (a, b), instructions in sorted(graph.items()):

        print(f"{a} <----> {b}")

        print(f"  Shared Instructions ({len(instructions)}):")

        for instr in instructions:
            print(f"    - {instr.upper()}")

        print()

#Main

def main():
    
    if not JSON_PATH.exists():
        print(f"ERROR: instr_dict.json not found at {JSON_PATH}", file=sys.stderr)
        sys.exit(1)
    if not MANUAL_SRC.exists():
        print(
            f"ERROR: ISA manual src directory not found at {MANUAL_SRC}",
            file=sys.stderr,
        )
        sys.exit(1)

    instructions = load_instructions(JSON_PATH)

    ext_groups = group_by_extension(instructions)
    multi_ext = find_multi_extension_instructions(instructions)
    print_tier1_summary(ext_groups, multi_ext)

    json_exts = build_extension_mapping(ext_groups)
    manual_exts = extract_manual_extensions(MANUAL_SRC)
    xr = cross_reference(json_exts, manual_exts)
    print_tier2_summary(xr)
    shared_graph = build_shared_instruction_graph(instructions)

    print_shared_graph(shared_graph)


if __name__ == "__main__":
    main()
