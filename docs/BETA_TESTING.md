# Isolated test builds on GitHub (repository owner)

M0 procedure for issues #23, #21 and #22. Testers download an installation ZIP
from GitHub themselves; no attachments need to be sent to them. This procedure
uses existing workflows and does not change stable publication or contributor PR
policy. It is statically checked against the 0.8.41 snapshot; the owner must verify
an actual GitHub run before treating the test path as accepted.

## Why a separate branch

- CI and MariaDB integration accept manual workflow dispatch. Both use read-only
  repository permissions. CI tests four Python versions; Python 3.11 builds the
  packages and uploads `mypicsdb3-build` after the Kodi checker.
- Deploy Kodi repository automatically publishes on pushes to `main` and also
  supports manual dispatch. **Never dispatch it on a test branch.**
- Release triggers on `v*` tags and does not mark them prereleases. **Never use
  a v* tag for a beta**, even one containing a beta suffix.
- Estuary upstream and auto-release workflows are unrelated; do not dispatch or
  modify them for this procedure. The auto-release workflow follows Pages on main.

Use a short-lived owner test branch; no PR is required for this owner workflow.
Use the exact base SHA and a clean checkout. For M0, verify the existing 0.8.41
build with no add-on version changes. On QNAP (see [owner guide](QNAP_GITHUB.md)):

```sh
cd /share/Public/Temp/work/Github/mypicsdb3
git status --short --branch
git switch main
git pull --ff-only origin main
git log -1 --oneline
git switch -c test/issue-23
# apply the reviewed stage patch on this branch, check and commit it
git push -u origin test/issue-23
```

Stop if the checkout is dirty, the base differs from the patch or the branch
already exists unexpectedly. No force pushes, no branch deletion containing
unmerged work, no automatic merge. The main branch is not changed here.

In GitHub, select **Actions > CI > Run workflow**, select `test/issue-23`, and
start it. Repeat with **MariaDB integration**. Check both run summaries for the
same branch and exact head SHA. Wait for all jobs to succeed. Confirm there is
no Pages deployment or stable Release from that test SHA. Concurrent legitimate
main activity is not a failure of isolation; compare the deployed commit SHA.

CI run summary > Artifacts > `mypicsdb3-build`. Sign-in and read access are
required; artifacts expire. Download and unpack the outer archive. Select the
inner `plugin.image.mypicsdb3-<version>.zip`, not the source archive, outer ZIP,
repository add-on or screensaver. Compare the inner package hash with the
included `SHA256SUMS.txt` (use the actual relative path in that manifest).
Share the exact CI run URL and SHA with the tester in the issue, not a ZIP file.
See [GitHub download instructions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts).

## Safety on Kodi

Use a separate test profile/installation and separate database copy (including
separate MariaDB schema and credentials if applicable); make and verify a backup
before a candidate that changes schema. Do not point test Kodi at the production
DB. Avoid auto-updates from the stable repository in the test installation.
Install the inner add-on ZIP using Install from zip file; retain compatible
existing dependencies. Do not install the bundled repository/skin just because
it is in the artifact. For M0 the candidate has the same 0.8.41 version; a download
and hash/ZIP inspection is sufficient to verify distribution. No production
reinstall needed. For M1 select a unique upcoming candidate version before
building; validate Kodi package ordering/installability with the current tools.
Do not assume a suffix is supported. A candidate may use the intended final
version only in an isolated profile, with exact commit/hash to distinguish builds;
explicitly reinstall the final package or recreate the profile rather than assuming
a same-version auto-update. No downgrade of a migrated DB: restore the backup.

## Report and stable handoff

Record stage/issue, CI and MariaDB run URLs, commit, version, SHA256, environment,
DB engine, source, expected/observed result, PASS/FAIL/NOT TESTED. Do not publish
private photos, names, credentials or sensitive paths. M0 gate: green runs at
same SHA, successful artifact download and checksum, no beta publication to
stable Pages/Release. The reporter need not test an unchanged M0 add-on.

For subsequent feature stages, send the reporter a link only after automated
checks. Owner and reporter perform targeted runtime tests. Each changed build
gets a new commit and run link. If the reporter cannot download artifacts or the
method leaks into stable distribution, stop and decide on an explicitly isolated
GitHub prerelease mechanism; do not create ordinary v* tags as a workaround.

Only after owner approval, review diff and integrate onto current main, rerun
checks if the base changed; remember that pushing main publishes Pages directly.
Verify the candidate before that push. After green CI/MariaDB/Pages for final SHA,
follow normal release tagging and installation verification. Never assume a green
build is external acceptance. No version bump or stable tag for M0 docs alone.
