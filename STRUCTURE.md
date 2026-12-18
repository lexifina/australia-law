# Structure

Commonwealth law of Australia: the Constitution in `constitution/`, and each Act of the Commonwealth Parliament a folder
in `acts/<year>/`, by the year of its citation as the Federal Register of Legislation gives it (the Privacy Act 1988,
No. 119, 1988, register title C2004A03712, is `acts/1988/privacy-act/`).

## Top-level folders

- `acts/<year>/`: one folder per Act, named after its name (`acts/1901/acts-interpretation-act-1901/`,
  `acts/1997/income-tax-assessment-act-1997/`, `acts/1988/privacy-act/`; 1,228 Acts in 105 years, at most 41 in one year). The year is
  the one in the Act's citation (`data/titles.csv`, column `citation`), so a renamed Act stays under the year it was made
  (`acts/1989/aboriginal-and-torres-strait-islander-act-2005/`).
- `constitution/`: the Commonwealth of Australia Constitution Act, with the covering clauses and the Constitution.
- `foreign/`: Imperial Acts that Australian law names, as reference texts.
- `data/`: tables the tools read and write (`titles.csv`, `labelled.csv`, `left-out.csv`, `versions/`, and `folders.json`,
  which maps each Act folder's name before 2026-12-17 to its path now; `paths.json` holds the same map, with the
  rules for a new Act's folder, in the form the shared publisher reads).
- `tools/`: the build, check and reading scripts (`aulaw.py` reads an Act on a given day).
- `vulnerabilities/` and `visualisations/`: each holds only a `README.md`.

Until 2026-12-17 every Act folder was at the top of the repository (`privacy-act/`, `crimes-act-1914/`). The commit
`Layout: Acts in acts/<year>/` moved them, file for file, with no change to any text. Commits and tags before it hold the
old paths (`privacy-act/2014-03-12`): `git log --follow acts/1988/privacy-act/s-013.md` follows a file across the move, and
`tools/aulaw.py` reads either layout (`python tools/aulaw.py 2015-01-01 privacy-act s6` still works).

## Inside a law folder

- `README.md`: the Act's files, with how often each changed.
- `intro.md`: the long title and preamble.
- `s-006.md`, `s-006A.md`, ...: one file per section, the number padded to three digits; the Constitution Act's covering
  clauses are `cc-1.md` to `cc-9.md`.
- `sch-1.md` and `sch-1/cl-01.md`: a schedule's heading and opening words, and its clauses.

## Top-level files

- `README.md`: what the repository is, the commands, how the dates and credits work.
- `REPRODUCE.md`: every source, how the history was built and how it is checked.
- `changes.csv`: every change, with the Act that made it and its day.
- `corpus.json`: how global-law reads this repository.

## History

Each commit is the day a change took effect, with the `In-force:` trailer giving the day exactly. Read one Act with
`git log -- acts/<year>/<name> <name>` (both paths, for the commits before the move) or
`python tools/aulaw.py <date> <name> [provision]`.
