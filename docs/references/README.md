# Reference papers

The PDFs are **not committed** — they are published Elsevier/Springer articles
and this repo is public. But Claude Code reads the working tree, not just git,
so putting them in a gitignored folder here makes them readable locally while
keeping them out of the repository.

## One-time setup

```bash
mkdir -p docs/references/papers
sudo apt install -y poppler-utils          # pdftotext, needed to read any PDF
```

Then copy the five PDFs into `docs/references/papers/`:

```
2018IJHMT_Ou.pdf              Ou et al. 2018, IJHMT 127:1084-1094
2021_Ou_Wire_Arc_Ou.pdf       Ou et al. 2021, IJHMT 167:120835
1995 Kumar and Bhaduri.pdf    Kumar & Bhaduri 1995, MMTB 26:611-624
1999MMTB_Yang.pdf             Yang & DebRoy 1999, MMTB 30:483-493
s40194021011231.pdf           Zhao et al. 2021
```

`.gitignore` already excludes `docs/references/papers/`. Verify with
`git status --porcelain docs/references/papers/` — it must print nothing.

## Why this matters

Before this, the papers lived only in the Claude project, which Claude Code
cannot reach. Every property value and every equation check had to be relayed
by hand through the user. That is the single biggest source of friction in this
project's history. Do not undo it.

## Reading a PDF

```bash
pdftotext -layout docs/references/papers/2021_Ou_Wire_Arc_Ou.pdf - | less
pdftotext -layout docs/references/papers/2018IJHMT_Ou.pdf - | grep -n -A20 'Table 1'
```

`-layout` preserves column structure, which matters for tables.

The thirteen PDFs already committed in `docs/analysis/` are our own generated
reports, not published papers, and are readable the same way once
poppler-utils is installed.

## Transcriptions

`ou-tables-reference.md` in this folder holds every Ou number we use, with four
documented errata. Prefer it over re-reading the PDF — it records corrections
the papers themselves get wrong.
