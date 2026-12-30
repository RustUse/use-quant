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

Use RustUse CLI 0.2.0-beta.2 for the facade check. Preview repairs with
`rustuse dev fix . --all` and review every suggested edit. Commit Cargo.lock
changes alongside the manifests. See RELEASING.md for registry checks.
