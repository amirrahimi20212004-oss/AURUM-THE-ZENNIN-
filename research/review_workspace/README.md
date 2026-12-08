# AURUM Review Workspace

The permanent shared location for **independent review** of AURUM work: research documents, specifications,
statistical analyses, mathematical derivations, software architecture, governance proposals, experiment reports and
other technical deliverables. Reviewers retrieve complete source documents directly from this directory on GitHub.

> **Placing a document here authorises nothing.** It is not approval, freezing, ratification or publication of the
> work, and it does not authorise implementation, testing, experiments, data access or changes to authoritative
> project files. Submissions here are **copies for review**. The authoritative project files stay where each
> project's governance places them, under that governance.

## Layout

```
research/review_workspace/
├── README.md              this file
├── REVIEW_PROTOCOL.md     how submissions are made, hashed, versioned and tracked
├── REVIEW_INDEX.md        the register of every submission and its review status
├── sui2/                  SUI-2 (state/uncertainty instrumentation, research/mbil/sui2)
│   └── v1_1/
│       ├── r1/            SUI-2 v1.1 drafts, revision r1 (pre-audit)
│       └── r2/            SUI-2 v1.1 drafts, revision r2 (post-audit, F1–F11)
├── aurum/                 AURUM-wide architecture, mission and cross-project material
├── gmis/                  GMIS / GMI governance and synthetic-foundation material
├── trading_systems/       trading-system research and engines
├── data_infrastructure/   data layers, loaders, access and integrity
└── other_projects/        anything that fits none of the above
```

Further project directories are created only when a submission needs one (REVIEW_PROTOCOL.md §2).

## How to review a submission

1. Find it in `REVIEW_INDEX.md` (submission ID, revision, status, objective, outstanding questions).
2. Open its directory and read `SUBMISSION.md` first: what to review, what is complete versus only proposed,
   unresolved decisions, known limitations and the project restrictions that still apply.
3. Check integrity: `sha256sum -c SHA256SUMS` in the submission directory must report `OK` for every file.
4. Earlier revisions stay in their own directories and are never overwritten, so revisions can be diffed directly
   (for example `diff -u sui2/v1_1/r1/<file> sui2/v1_1/r2/<file>`).

## Status values

`AWAITING REVIEW`, `UNDER REVIEW`, `REVISION REQUIRED`, `OWNER DECISION REQUIRED`, `OWNER APPROVED`.
**Only the repository owner can grant `OWNER APPROVED`.** No assistant or reviewer may set it on its own judgment.
