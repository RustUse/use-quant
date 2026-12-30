# Adding a focused crate

1. Create `crates/use-<name>/` with a package manifest, README, both license
   texts copied from the root, `src/lib.rs` and a public API test under `tests/`.
   Start with the manifest in `crates/use-factor`. Set the name, description,
   keywords, homepage and docs.rs URL. Inherit workspace metadata and lints.
   Use `publish = false` until a release has been agreed.
2. Keep fallible constructors explicit. Document valid ranges, units, errors and
   edge cases. Include the README as crate documentation, forbid unsafe code and
   exercise a working example as a doctest. Prefer deterministic invariant tests.
3. Add a versioned path entry under `[workspace.dependencies]` in root
   `Cargo.toml`. Inherit it as an optional facade dependency. Add the
   `dep:use-<name>` feature, any public prerequisites and a `full` entry.
4. Gate the module in `src/lib.rs` and common imports in `src/prelude.rs`.
   Exercise the feature alone in `tests/facade.rs` with a test named
   `feature_<name>` (replace hyphens with underscores). Set required features for
   each new example. Update the root README and release inventory together.
5. Follow CONTRIBUTING.md. An unplanned package must fail release validation
   until its version, dependency wave and publishing permissions are reviewed.
