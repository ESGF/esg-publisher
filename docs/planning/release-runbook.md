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
7b. Checks that the version on `main` matches the release. The docs build reads its version from `pyproject.toml`, so a mismatch would publish docs showing the wrong version.
8. Prints the notes and asks `Proceed with release? (yes/N)`.
9. Verifies the release commit on `main` has the release version in `pyproject.toml`, and that the tag does not already exist locally or on origin. Refuses before anything is pushed.
10. Pushes `main` and `integration`. Pushing `integration` carries the version bump to the branch, so `origin/integration` matches the docs.
11. Creates the annotated tag on the verified `main` commit, and pushes it. The tag push triggers PyPI publishing and the GitHub Release.

Steps 7b, 9, 10 and 11 are from PR #389. Until that merges, `release.sh` on
`integration` still tags `HEAD` and does not push `integration`. Check which
version of the script you have before relying on these steps.

Read the generated notes at step 8 before answering `yes`. Answering `N` stops
before anything is pushed, and prints the manual commands.

**Where the tag lands.** On the pre-#389 script, the tag step uses whatever `HEAD` is when it runs. That is `main`, after the merge, so the tag points at the merge commit,
which includes the version bump from step 3. Do not switch branches or run
other git commands in the repo while the script is running. In v5.5.6 a
checkout during the run left the tag on the notes commit, whose
`pyproject.toml` still said `5.5.5`.

**Running from a script or an agent.** `conda run` does not pass stdin to the
script, so piped answers (`printf 'y\nyes\n' | ...`) never reach the prompts
and the script exits at the first one. Put the env's `bin` directory first on
`PATH` and call bash directly:

```bash
printf 'y\nyes\n' | PATH=$HOME/conda/envs/testpub/bin:$PATH bash ./scripts/release.sh 5.5.6
```

Rehearse the release in a throwaway clone with a local bare repo as `origin`
before running it for real. This is how the script was checked for v5.5.6.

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

Check the commit the tag points to before doing anything else. The `^{}` line is
the commit; the plain line is the tag object, and the two hashes differ:

```bash
git ls-remote origin 'refs/tags/v5.5.6' 'refs/tags/v5.5.6^{}'
git show <commit>:pyproject.toml | grep -m1 '^version'
```

If the commit does not have the release version in `pyproject.toml`, the tag is
wrong. Check PyPI before changing it: if the publish run failed with
`400 File already exists`, nothing was published for that version.

To move a wrong tag onto the bumped commit on `main` (this was done for v5.5.6):

```bash
git push origin :refs/tags/v5.5.6                     # delete the remote tag
git tag -a v5.5.6 <bumped-main-commit> -F <message-file>
git push origin v5.5.6
```

Then confirm the publish workflow runs on the new commit and that PyPI serves
the version. Deleting a public tag is not easy to undo, so get agreement first.

## Verifying a release

- `git ls-remote origin 'refs/tags/vX.Y.Z^{}'` points at the intended merge commit on `main`.
- GitHub Actions `publish-pypi.yml` run for the tag succeeded.
- The GitHub Release has the expected notes.
- `pip install esgcet==X.Y.Z` installs and `esgpublish --version` reports the new version.
- Conda-forge bot PR appears within about 24–48 hours (see `scripts/conda-forge-release.md`).

## Lessons from v5.5.6

- **The docs show what the tag contains, not what is on `main`.** Read the Docs builds `stable` from the newest tag, and reads the version from `pyproject.toml` at that commit. The v5.5.6 tag first pointed at a commit that said 5.5.5, so the stable docs said 5.5.5 until the tag was moved. Check the tagged commit's version, not just `main`.
- **Read the Docs does not always pick up a new tag automatically.** After pushing the tag, check the project's Versions page (or `GET /api/v3/projects/<slug>/versions/`). If `vX.Y.Z` is missing, sync versions. Then activate it. `stable` moves on its own once the new tag is active.
- **Read the Docs API needs a token for writes.** Keep it in a file under `$HOME` with `600` permissions, not in the repo or on the command line. Reads work without one.
- **Check `main` and `latest` as well as `stable`.** `main` tracks the `main` branch, so it shows the bump as soon as `main` is pushed. `latest` is a separate, inactive branch alias and needs activating to show anything.

- A tag must point at the bumped commit on `main`. The first v5.5.6 tag pointed at the notes commit on `integration` (version 5.5.5), so the publish build tried to upload 5.5.5, which already existed on PyPI, and was rejected with `400 File already exists`.
- Do not change branches while `release.sh` is running. On the pre-#389 script the tag goes wherever `HEAD` is when it is created.
- `conda run` does not forward stdin. Use the env's `bin` on `PATH` for scripted answers.
- A version that already exists on PyPI cannot be re-uploaded. If a release fails at upload, check the version before retagging.
- Verify the publish run and the GitHub release after the tag push, not only the script's "Release initiated" line.

## Lessons from v5.5.5

- Run the script from a clean `integration`, with the stash list empty.
- A stash popped onto the release branch will conflict with the version bump. Clear or back up stashes before a release.
- The first release run failed on a test that depended on a local token file. Run the full suite from a clean checkout of `integration` before the release, not just the touched tests.
- Check the tag through `^{}` (the commit), not the plain tag line (the tag object).
- A CI failure on one Python version can be a missing test fixture (here, the `cmip6plus` esgvoc project). Compare the CI workflow's installed projects with the ones the tests need.
