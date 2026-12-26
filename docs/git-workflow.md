# Git workflow

| Branch | Purpose |
| --- | --- |
| `devyansh` | Devyansh's default branch for development |
| `akhil` | Akhil's default branch for development |
| `working` | Shared integration branch for both developers |
| `main` | Verified production version, intended for hosting |

```text
devyansh ──┐
           ├──> working ──> main ──> hosting
akhil ─────┘
```

GitHub has one repository default branch. Each developer uses their personal
branch as the checked-out branch in their own clone. The Render blueprint targets `main`. Local v2 work is on `codex/balanced-dataset-v2`.

## First-time setup

Devyansh:

```bash
git clone --branch devyansh https://github.com/akhilt2/IT-Ticket-Analysis.git
cd IT-Ticket-Analysis
```

Akhil:

```bash
git clone --branch akhil https://github.com/akhilt2/IT-Ticket-Analysis.git
cd IT-Ticket-Analysis
```

Akhil needs collaborator write access to push his branch.

## Daily development

Start with a clean working tree. Commit unfinished work before merging shared
changes. These commands are for Devyansh; Akhil substitutes `akhil` for `devyansh`.

```bash
git switch devyansh
git pull --ff-only
git fetch origin
git merge origin/working
# Implement a feature and run the project's available checks.
git add <changed-files>
git commit -m "feat: describe the change"
git push
```

Open a pull request from your personal branch into `working`. Set the target
branch explicitly to `working`, review the diff, and merge after the feature works.
Use a merge commit to preserve the shared history of these long-lived branches.
Coordinate overlapping file changes early.

## Resolve feature conflicts

If the pull request conflicts, merge the latest `working` into your personal
branch and resolve the feature there:

```bash
git fetch origin
git merge origin/working
# Edit conflicted files, remove conflict markers, and keep the intended behavior.
git add <resolved-files>
git commit
# Run the project's available checks, then publish the resolution.
git push
```

Use `git merge --abort` to cancel an in-progress conflict resolution. After a
feature is integrated, both developers merge the updated `origin/working` into
their personal branches before starting the next feature. Keep published history
intact and use ordinary pushes.

## Release to hosting

Test the combined features on `working`, then open a pull request with base
`main` and head `working`. Review and merge the verified release. The [Render blueprint](../render.yaml) enables deployment on commits to main. Check that the release includes migration 004 and the matching classifier and corpus before promoting v2.
