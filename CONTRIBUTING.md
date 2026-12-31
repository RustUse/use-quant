# Contributing to use-quant

Start from main and open a focused pull request. Describe the affected crates,
the numeric convention and any consumer migration. Include a failing regression
case for a bug and a passing example for a new API. Use CRATE_TEMPLATE.md when
adding a child. Keep the facade limited to feature selection and re-exports.

Use Rust 1.95.0 with rustfmt and Clippy. Run from the repository root.

```sh
cargo fmt --all -- --check
cargo check --locked --workspace --all-targets --all-features
cargo clippy --locked --workspace --all-targets --all-features -- -D warnings
cargo test --locked --workspace --all-features
cargo test --locked --workspace --no-default-features
cargo doc --locked --workspace --all-features --no-deps
cargo package --workspace --locked --all-features
cargo publish --workspace --locked --dry-run
rustuse ci check . --deny-warnings
```

For the facade check, use a RustUse CLI build that recognizes `release.yml`,
such as [3baaef5](https://github.com/RustUse/cli/commit/3baaef58d936e6ba6522e28390a259f48d59627c).
Earlier builds also report 0.2.0-beta.2 but can flag the retired workflow
filename as missing. Preview repairs with
`rustuse dev fix . --all` and review every suggested edit. Commit Cargo.lock
changes alongside the manifests. See RELEASING.md for registry checks.

## API compatibility

With `cargo-semver-checks` 0.52.0 installed, run
`python3 -B .github/automation/check_semver.py <base-sha>` from the workspace
root. Use the PR base commit from your local Git history. The advisory checks
all workspace members with all features under patch compatibility rules, even
when a prerelease version is unchanged. Review intentional breaks explicitly.

When upgrading the checker, verify its summary format against the coverage
tests. Keep `tests/facade.rs` in sync with public prelude exports because the
checker can miss removed re-exports from other crates.

## Release checks

Run these commands from a clean checkout with Python 3.11 or newer.
Use the full PR base SHA for the history comparison. Fetch tags and the
base commit first. The history check needs crates.io access for new records.

```sh
python3 -B -m unittest discover -s .github/automation -v
python3 -B .github/automation/release.py check
python3 -B .github/automation/release.py check-history <base-sha>
python3 -B .github/automation/check.py consumers
python3 -B .github/automation/check.py packages
python3 -B .github/automation/check.py independent
actionlint
```

Update the plan, dependency requirements, lockfile and release notes
together. The notes list every target in alphabetical order. Keep published
identities intact. See [RELEASING.md](RELEASING.md) for registry checks.
