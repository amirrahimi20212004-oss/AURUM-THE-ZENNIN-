# AURUM Review Workspace — Submission Protocol

Applies to every submission in `research/review_workspace/`, for every AURUM project.

## 1. Principles

1. **Complete sources, not summaries.** Submit the full documents under review, unaltered. A summary may accompany
   them but never replaces them.
2. **Append-only.** A submitted file is never edited, overwritten, moved or deleted. A correction is a new revision
   in a new directory.
3. **Integrity.** Every submitted document has a SHA-256 hash, recorded in the submission's `SHA256SUMS`, its
   `SUBMISSION.md` and `REVIEW_INDEX.md`.
4. **Traceability.** Every submission records the source commit (the repository state the documents describe or were
   prepared against), the submission commit (the commit that adds them here) and the revision.
5. **Completed versus proposed.** Each submission states explicitly what work has actually been done (run, verified,
   frozen, approved) and what is only drafted or proposed.
6. **No authorisation by placement.** Submitting does not authorise implementation, testing, experiments, data
   access, publication, freezing or changes to authoritative project files. Every project-specific governance rule,
   authorisation restriction, freeze and hash check still applies in full.
7. **Owner approval.** Only the repository owner can grant `OWNER APPROVED`. It is recorded only when the owner
   states it explicitly, with the date and the owner's wording.

## 2. Directory placement

```
research/review_workspace/<project>/<version-or-subject>/<revision>/
```

* `<project>`: an existing top-level project directory (`sui2`, `aurum`, `gmis`, `trading_systems`,
  `data_infrastructure`, `other_projects`). A new project directory is created only when a submission needs one and
  none fits; it is added to `README.md`.
* `<version-or-subject>`: the version or subject under review, e.g. `v1_1`.
* `<revision>`: `r1`, `r2`, … in submission order. Never reused.

## 3. Contents of each submission directory

| File | Content |
|---|---|
| The documents | Byte-exact copies of the source documents |
| `SHA256SUMS` | `sha256sum` output for every submitted document (verifiable with `sha256sum -c SHA256SUMS`) |
| `SUBMISSION.md` | Submission ID; project and subject; revision; date; source commit; where the documents came from; hash table; review objective (exactly what needs independent review); completed work vs proposed work; unresolved decisions; known limitations; project restrictions in force; relation to earlier revisions. The submission commit is recorded in `REVIEW_INDEX.md` (a file cannot contain the hash of the commit that adds it) |

## 4. Procedure

1. Verify the repository, branch and working tree; record the source commit.
2. Copy the documents byte-for-byte into a **new** revision directory; verify with `cmp` and SHA-256 against the
   source.
3. Write `SHA256SUMS` and `SUBMISSION.md`.
4. Add the submission to `REVIEW_INDEX.md`.
5. Commit and push on the branch authorised for the task. After the commit exists, record its SHA as the submission
   commit in `REVIEW_INDEX.md` (in a follow-up commit; earlier submission files are not touched).
6. Report the paths, hashes, commits and status to the owner.

## 5. Status values

| Status | Meaning |
|---|---|
| AWAITING REVIEW | Submitted; no review has started |
| UNDER REVIEW | An independent reviewer is examining it |
| REVISION REQUIRED | Review found issues needing a new revision (the next revision supersedes it) |
| OWNER DECISION REQUIRED | Review is complete enough that progress waits on owner decisions |
| OWNER APPROVED | The owner has explicitly approved it. Set only on the owner's explicit statement |

Status changes are made only in `REVIEW_INDEX.md`, with a dated line in the submission's history column. Approval
of a submission is not approval of anything outside it, and in particular does not by itself authorise
implementation, execution or freezing unless the owner says so explicitly.
