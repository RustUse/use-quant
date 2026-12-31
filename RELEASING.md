# Coordinated release

## Review the inventory

Follow [CONTRIBUTING.md](CONTRIBUTING.md). Review the [inventory](RELEASE.md),
[plan](.github/release-plan.toml), versioned notes and dependency minimums.
Keep automatic version selection and mirroring disabled. Only 0.2.x children
and 0.2.x-beta.N facades are eligible. Obtain separate authorization for
each dispatch and use one full reviewed main SHA throughout.

Each published name and version has an immutable source commit and archive
SHA-256. The initial records come from the beta.1 tag and crates.io archives.
The PR base protects existing records. Append new records in a follow-up PR
after publication, before advancing targets. Update RELEASE.md and the
changelog then. A reused child must have the same packaged files, including
its normalized manifest, excluding only Cargo VCS metadata.

## Trusted Publishing

Confirm all twelve crates bind GitHub repository `RustUse/use-quant` to
`release.yml` with a blank environment and mandatory Trusted Publishing.
Dry runs cannot verify these settings. Check branch and tag protections,
workflow access and existing drafts manually. Read-only tokens may miss
drafts. There is no environment approval prompt. Only the publish job can
request an OIDC token. Only finalization has contents write access.

## Verify a completed release

All twelve beta.2 targets have publication records. From the repository
root, run `python3 -B .github/automation/release.py consumers` to check
the registry archives and run isolated consumers without publishing.
Keep child READMEs byte-identical when reusing published archives.

## Operator sequence for a new release

1. Run **Coordinated Release** in `verify` mode. Review all twelve targets,
   pending uploads, CI including Windows GNU, Publish Readiness, SemVer,
   security checks and SBOM. Match pending uploads to the reviewed plan.
2. Approve `independent` for changed independent children. Check the isolated registry
   consumer and all eight independent records.
3. Approve `dependent` for changed dependent children. Check the direct series
   consumer and all eleven child records. Run **Facade Publish Readiness**
   separately on the same main SHA to rehearse with published children.
4. Approve `facade` for the new facade version. Review the read-only
   consumer job. It checks exact registry versions, sources and checksums
   before running each program with a frozen lockfile.
5. After separate tag and prerelease approval, run `finalize`. All twelve
   archives and consumers must pass before the write job starts. Verify
   the lightweight tag SHA, prerelease URL and versioned notes.

Skip waves with no new targets. After an upload failure or timeout, inspect
the registry first. Request approval to retry the same wave on the original
SHA. Verified uploads are skipped. A failed consumer leaves uploads intact.
Recheck from the approved checkout with
`python3 -B .github/automation/release.py consumers independent`, replacing
`independent` with `dependent` or `facade` as appropriate. Finalization can
resume after tag creation and preserves a matching prerelease. Stop for
review if main moves or any archive, tag, release or checksum conflicts.
Never move a tag or overwrite a publication.
