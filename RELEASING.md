# Coordinated release

## Before approval

Use RELEASE.md for the inventory. Run CONTRIBUTING.md checks and review the
versioned notes. The Release Plan workflow verifies exact versions and package
relationships. Automatic version bumps are disabled.

## Trusted Publishing

Like rustuse-cli, [the release workflow](.github/workflows/release.yml)
uses GitHub OIDC without a GitHub environment. Within this workflow, only the
publication job can request a crates.io token. Only the finalization job can
write tags and GitHub releases. There is no deployment reviewer prompt.
Review who can run or change workflows, including on other branches. Check
branch and tag protections before dispatch.

After the rename lands on `main`, update the facade and all eleven children
listed in [RELEASE.md](RELEASE.md) before publishing any wave. Open
**Settings → Trusted Publishing** for each crate.

1. Add a GitHub publisher with repository owner `RustUse`, repository name
   `use-quant` and workflow filename `release.yml`. Leave the environment blank.
2. Verify the new entry, then remove the old `release-plz-release.yml`
   publisher. Keep **Require trusted publishing for all new versions** enabled.

Confirm all twelve crates have the new binding. A successful dry run cannot
verify the registry's publisher settings.

## Operator sequence

Obtain explicit maintainer authorization for each mutation. Use the same
reviewed full main SHA throughout. A merge, push or tag cannot start this
workflow. Dispatch **Coordinated Release** on main with that SHA.

1. Choose `verify` for a read-only rehearsal. Check CI, including Windows GNU,
   Publish Readiness, the SBOM and all security checks. Every wave verifies
   all twelve registry targets, including any already present in later waves.
   Missing future versions are expected. Check drafts manually as the read-only
   token may not see them. Finalization checks releases with write access before
   creating a tag and again before creating the prerelease.
2. After approval choose `independent`. Wait for all eight verified registry
   records before proceeding.
3. After approval choose `dependent`. This publishes the three remaining
   children. Dispatch **Facade Publish Readiness** at the same main SHA to
   verify every child and rehearse the facade against the live registry.
4. After approval choose `facade`. Verify the beta archive and test an external
   consumer pinned to `=0.2.0-beta.1` with both selected features and `full`.
5. After explicit tag and release approval choose `finalize`. This checks all
   twelve archives again, creates the single lightweight facade tag and posts
   the reviewed notes as a GitHub prerelease. Verify the tag SHA and release URL.

## Recovery

A timeout, missing prerequisite, yanked version, checksum failure or conflicting
source stops progress. Inspect the registry and logs first. For propagation or
token failures, request approval to repeat the same wave with the original SHA.
Matching archives are skipped. Finalization can resume after tag creation and
will leave a matching prerelease intact. Never overwrite a tag or republish a
version. If main moved or provenance differs, stop for a new reviewed plan.
Keep every RustUse version below 0.3.0 until the owner manually changes policy.
