# RISC-V Extension Cross-Reference Tool

A Python and Flask-based tool that parses the RISC-V instruction database, groups instructions by extension tags, and visualizes the results through both CLI output and a web interface.

It also cross-references extensions with the RISC-V ISA manual AsciiDoc sources.

---

## Features

- Parse `instr_dict.json`
- Group instructions by extension
- Generate summary table
- Cross-reference extensions with ISA manual sources
- CLI-based output
- Flask-based web interface

---

## Requirements

- Python 3.9+
- Git

---

## Installation

Clone the repository:

```bash
git clone https://github.com/mritunjayyy07/riscv-crossref-tool-webapp.git
cd riscv-crossref-tool-webapp
```
## Additional Setup

Clone the RISC-V ISA manual repository:

```bash
git clone https://github.com/riscv/riscv-isa-manual.git
```

Place it in the project root directory.

---

## Running the Program

```bash
python3 riscv_crossref.py
```

---

## Sample Output

```text
======================================================================
TIER 1 — INSTRUCTION SET PARSING SUMMARY
======================================================================

Extension            | Count | Example Mnemonic
------------------------------------------------
a                    | 22    | AMOADD_D
c                    | 34    | C_ADD
```

---

## Running the Web App

```bash
python3 app.py
```

Then open:

```text
http://127.0.0.1:5000
```
---



## Testing

Run the tests using:

```bash
pytest -v
```

---

## Assumptions and Design Decisions

- Instructions may belong to multiple extension tags.
- Extensions are grouped using a dictionary-based approach for fast lookup.
- `defaultdict` was used to simplify grouping logic.
- The project was initially implemented in a single Python file for simplicity and easier debugging.
- Relative paths are used so the script can run from any machine after cloning the repository.
- Missing or malformed extension fields are skipped safely during parsing.

---

## Author

Mritunjay Rai