# Release Runbook

How to cut an esgcet release with `scripts/release.sh`, what to check before
running it, and how to recover when it stops partway. Written after the v5.5.5
release, which hit a stash conflict and a failed test run.

See also `release-automation-plan.md` for the longer-term automation plan.

## Before you run the script

Run these from the repo, on `integration`, with `testpub` active:

```bash
git checkout integration
git pull
git status -sb                  # expect: clean, up to date with origin/integration
git stash list                  # note any stashes; do not rely on them for a release
grep -m1 '^version' pyproject.toml
```

Checklist:

- [ ] Working tree is clean (`git status` shows nothing to commit).
- [ ] All intended PRs are merged into `integration`, and their CI is green on the merge commit.
- [ ] `docs/whatsnew.rst` has a section headed exactly `v<version>` with bullets in the form `  * **Title**: text`. The script builds the Highlights list from those bullets.
- [ ] `pyproject.toml` version is either the release version (the script skips the bump) or the old version (the script prompts to bump).
- [ ] Full suite passes locally: `pytest tests/ -q`.
- [ ] Remote `main` has no unexpected commits: `git log --oneline origin/main..origin/integration` should show only what you intend to release.

## Running the script

```bash
./scripts/release.sh 5.5.5
```

The script runs these steps in order:

1. Checks the branch is `integration` (warns otherwise).
2. Refuses to run with uncommitted changes.
3. Checks or bumps the version in `pyproject.toml`, and commits the bump on the current branch.
4. Runs the test suite on `integration`.
5. Checks out `main`, pulls `origin/main`, and merges `integration` into it.
6. Runs the test suite again on `main`.
7. Writes `RELEASE_NOTES_<version>.md` from the `whatsnew.rst` section.
8. Prints the notes and asks `Proceed with release? (yes/N)`.
9. On `yes`: pushes `main`, creates the annotated tag, and pushes the tag. The tag push triggers PyPI publishing and the GitHub Release.

Read the generated notes at step 8 before answering `yes`. Answering `N` stops
before anything is pushed, and prints the manual commands.

## Known behaviour to be aware of

- **Version bump is committed before tests run (step 3).** If the tests fail at step 4, the bump commit is already on `integration`. It is harmless if you fix the tests and rerun, but it is still a local commit to clean up if you abandon the release.
- **Tests run twice (steps 4 and 6).** A failure at step 4 stops the release before merging. Step 6 catches anything that only breaks after the merge.
- **Local-only test state can break the suite.** `tests/unit/test_stac_client.py` loads `~/.esgf2-publisher.json` (the default `token_storage_file`). A Globus token file at that path with no per-node entries made the EGI tests fail on a developer machine but not on CI. Fixed in v5.5.5, but if a test fails only locally, check for stray files in `~`.
- **Merge into `main` is local until step 9.** Nothing is published until `yes`. Local `main` can diverge from `origin/main` safely until then.
- **Highlights depend on bullet format.** The extraction matches lines starting with two spaces, `*`, and `**`. A section that uses a different indent produces an empty Highlights list, and the script stops with `No release notes found`.

## If the script stops partway

Find out which step failed from the last lines of output, then check the state:

```bash
git status -sb
git log --oneline -3
git reflog -10
git stash list
```

Common cases:

### Stopped at step 2 (uncommitted changes)

Nothing has changed. Commit or discard the changes, then rerun.

### Stopped at step 4 (tests failed on integration)

The version bump may be committed. Fix the failure on `integration`, push, and rerun. If you want to abandon the release, reset the bump:

```bash
git reset --hard origin/integration    # discards local commits on integration; check first
```

### Stopped at step 5 or 6 (merge or tests on main)

Local `main` now contains the merge. Nothing has been pushed. Reset `main` to the remote state, then fix and rerun:

```bash
git checkout integration
git branch -f main origin/main         # only after confirming origin/main is what you expect
git status -sb
```

### Stopped with a conflict (e.g. `Stashed changes` markers)

This happened in v5.5.5. A stash was applied onto the working tree and conflicted with the version bump. The conflict markers in `pyproject.toml`, `docs/conf.py`, or `docs/index.rst` are not part of the release.

1. Back up the working-tree changes first: `git diff HEAD > /tmp/release_conflict_$(date +%Y%m%d%H%M%S).patch`.
2. Confirm the stash is not needed: `git stash show --stat stash@{0}`. Do not drop it until you are sure. In v5.5.5 it was an old May WIP.
3. Reset tracked files to the branch you are releasing from: `git reset --hard HEAD`.
4. Delete any leftover `RELEASE_NOTES_*.md`.
5. Rerun the script from `integration`.

### Stopped after the tag was pushed

Do not delete or recreate the tag without checking the remote. Verify the commit it points to:

```bash
git ls-remote origin 'refs/tags/v5.5.5^{}'      # the ^{} line is the commit; the plain line is the tag object
```

## Verifying a release

- `git ls-remote origin 'refs/tags/vX.Y.Z^{}'` points at the intended merge commit on `main`.
- GitHub Actions `publish-pypi.yml` run for the tag succeeded.
- The GitHub Release has the expected notes.
- `pip install esgcet==X.Y.Z` installs and `esgpublish --version` reports the new version.
- Conda-forge bot PR appears within about 24–48 hours (see `scripts/conda-forge-release.md`).

## Lessons from v5.5.5

- Run the script from a clean `integration`, with the stash list empty.
- A stash popped onto the release branch will conflict with the version bump. Clear or back up stashes before a release.
- The first release run failed on a test that depended on a local token file. Run the full suite from a clean checkout of `integration` before the release, not just the touched tests.
- Check the tag through `^{}` (the commit), not the plain tag line (the tag object).
- A CI failure on one Python version can be a missing test fixture (here, the `cmip6plus` esgvoc project). Compare the CI workflow's installed projects with the ones the tests need.
