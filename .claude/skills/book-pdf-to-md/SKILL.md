---
name: book-pdf-to-md
description: Prepare a book PDF in books-pdf/ for conversion into per-chapter Markdown files in books-md/<Book-Name>/ using the local pdf_to_md.py tool. Use when the user adds a new book PDF and wants it split into chapters.
---

# Book PDF → chapter Markdown

Tool: `tools/pdf-to-md/pdf_to_md.py` (needs `pdftotext` on PATH, no pip packages).

## Steps

1. **Create the book folder**: `books-md/<Book-Name>/` (Title-Case-With-Dashes).
2. **Find the section titles.** Read the PDF's table of contents with the Read tool (`pages: "1-10"`)
   or `pdftotext -f 1 -l 10 BOOK.pdf - | head -40`. Only look at structure; don't dump body text.
3. **Write `books-md/<Book-Name>/sections.txt`**, one section per line in reading order:
   ```
   prologue   | Prologue title exactly as printed in the body
   chapter-1  | Chapter title as printed in the body | Chapter 1: Display Heading
   -          | Notes          # '-' = boundary only, text is dropped
   ```
   Titles in the body often drop the chapter number shown in the TOC. Match the body text.
   Put `-` boundaries on back matter (Acknowledgments, Notes, Index…) so it is excluded.
4. **Dry-run** and check that every section is found and that the word counts and subheadings look right:
   ```
   PYTHONIOENCODING=utf-8 python tools/pdf-to-md/pdf_to_md.py "books-pdf/<file>.pdf" books-md/<Book-Name> books-md/<Book-Name>/sections.txt --dry-run
   ```
   - "Section title not found": copy the exact line from `pdftotext` output (watch for curly quotes, dashes, line wraps).
   - A section that is too small or too large means a title matched in the wrong place; make the title more specific.
5. **Give the user the same command without `--dry-run`** to run themselves. It writes `<name>.md` for each section plus `full-book.md`.

## Output format

- `# Heading` per section; short ALL-CAPS lines in the body become `## …`.
- Paragraphs split across page breaks are re-joined; bare page-number lines are dropped.
- Footnote reference numbers stay attached to words (e.g. `brain"1`). This comes from the PDF's text layer.
