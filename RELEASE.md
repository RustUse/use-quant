# Release inventory

The [beta.1 release](.github/release-notes/v0.2.0-beta.1.md) published the
facade at 0.2.0-beta.1 and eleven children at 0.2.0 from `b57a841`.

The [beta.2 prerelease](https://github.com/RustUse/use-quant/releases/tag/v0.2.0-beta.2)
was finalized on 2026-12-31 (UTC). Three crates were published from
[`d7d0d1b`](https://github.com/RustUse/use-quant/commit/d7d0d1b9748780ddefc8fbb871e5230582f2c961).
The other nine retain their original beta.1 archives. See the
[release notes](.github/release-notes/v0.2.0-beta.2.md) for API changes and
the [release plan](.github/release-plan.toml) for source commits and SHA-256 checksums.

| Wave | Published for beta.2 | Reused at 0.2.0 |
| --- | --- | --- |
| Independent | use-return 0.2.1 | use-market-price, use-drawdown, use-factor, use-portfolio-weight, use-risk, use-signal-score, use-volatility |
| Dependent | use-price-series 0.2.1 | use-bar, use-tick |
| Facade | use-quant 0.2.0-beta.2 | — |

Bar and tick depend on market price. Price series depends on market price
and return. The facade has eleven optional dependencies.

The single facade tag is `v0.2.0-beta.2`. The registry records each child
version individually. A source tag alone is insufficient proof of publication.
The historical v0.1.0 tag points to 31c41649, while the 0.1.0 crate archives
record 0772b533. Preserve the historical records and use the archive provenance
when comparing published APIs.
