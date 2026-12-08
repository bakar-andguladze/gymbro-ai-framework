"""Split a book PDF into per-chapter Markdown files plus a combined full-book file.

Requires `pdftotext` (poppler) on PATH. No Python dependencies.

Usage:
    python pdf_to_md.py BOOK.pdf OUT_DIR SECTIONS.txt [--dry-run]

SECTIONS.txt lists the book's sections in reading order, one per line:
    file-name | Title exactly as it appears in the PDF body | Optional heading for the .md
Lines starting with '-' are boundaries only (e.g. Notes, Index): text from there
up to the next listed section is dropped. Lines starting with '#' are comments.

Example:
    prologue  | Prologue: Fasting to Find Your Best Self
    chapter-1 | Fasting is Only in Your Head | Chapter 1: Fasting is Only in Your Head
    -         | Notes

Heading rules: each section becomes '# Heading'; short ALL-CAPS lines inside a
section become '## ...'. Paragraphs split across page breaks are re-joined.
--dry-run prints the detected outline and word counts without writing files.
"""
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

TERMINAL = tuple('.!?:;"”’\')]…')


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def load_sections(path: Path):
    sections = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        parts = [p.strip() for p in raw.split("|")]
        name, title = parts[0], parts[1]
        heading = parts[2] if len(parts) > 2 and parts[2] else title
        sections.append({"name": name, "title": title, "heading": heading, "skip": name == "-"})
    return sections


def extract_lines(pdf: Path):
    out = subprocess.run(
        ["pdftotext", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, check=True
    ).stdout.decode("utf-8")
    lines = []
    for page in out.split("\f"):
        for ln in page.splitlines():
            ln = ln.strip()
            if ln and not re.fullmatch(r"\d{1,4}", ln):  # drop bare page numbers
                lines.append(ln)
    return lines


def is_heading(ln: str) -> bool:
    letters = [c for c in ln if c.isalpha()]
    return 2 <= len(letters) and len(ln) <= 80 and all(c.isupper() for c in letters)


def to_blocks(lines):
    """Re-join paragraphs broken by page breaks; tag headings and list items."""
    blocks = []
    for ln in lines:
        if is_heading(ln):
            blocks.append(("h", ln))
            continue
        prev = blocks[-1] if blocks else None
        if prev and prev[0] == "p" and not prev[1].endswith(TERMINAL) and ln[:1].islower():
            blocks[-1] = ("p", prev[1] + " " + ln)
        else:
            blocks.append(("p", ln))
    return blocks


def render(section, blocks):
    md = [f"# {section['heading']}", ""]
    for kind, text in blocks:
        md += [f"## {text}" if kind == "h" else text, ""]
    return "\n".join(md).rstrip() + "\n"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    if len(args) != 3:
        sys.exit(__doc__)
    pdf, out_dir, sec_file = Path(args[0]), Path(args[1]), Path(args[2])
    sections = load_sections(sec_file)
    lines = extract_lines(pdf)
    normed = [norm(l) for l in lines]

    # Locate each section title, searching forward from the previous match
    # (skips the table of contents, where titles run together on one line).
    pos, starts = 0, []
    for s in sections:
        target = norm(s["title"])
        idx = next((i for i in range(pos, len(lines)) if normed[i] == target), None)
        if idx is None:
            sys.exit(f"Section title not found as its own line: {s['title']!r}")
        starts.append(idx)
        pos = idx + 1

    full, report = [], []
    for i, s in enumerate(sections):
        end = starts[i + 1] if i + 1 < len(sections) else len(lines)
        if s["skip"]:
            continue
        blocks = to_blocks(lines[starts[i] + 1 : end])
        md = render(s, blocks)
        heads = [t for k, t in blocks if k == "h"]
        report.append(f"{s['name']:<16} line {starts[i]:>5}  {len(md.split()):>6} words  {len(heads)} subheadings: {heads}")
        full.append(md)
        if not dry:
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / f"{s['name']}.md").write_text(md, encoding="utf-8")
    if not dry:
        (out_dir / "full-book.md").write_text("\n".join(full), encoding="utf-8")
    print("\n".join(report))
    print(f"\n{'(dry run) ' if dry else ''}{len(report)} sections -> {out_dir}")


if __name__ == "__main__":
    main()
