# Release inventory

The candidate is `use-quant 0.2.0-beta.1` with eleven children at `0.2.0`.
Version-controlled [release notes](.github/release-notes/v0.2.0-beta.1.md)
describe the coordinated prerelease. See CHANGELOG.md for migration details.

| Wave | Packages | Registry prerequisites |
| --- | --- | --- |
| 1 | use-market-price, use-return, use-drawdown, use-factor, use-portfolio-weight, use-risk, use-signal-score, use-volatility | None |
| 2 | use-bar, use-tick, use-price-series | Market price for all three, also return for series |
| 3 | use-quant | All eleven children |

Use one facade tag for this coordinated release. The registry records each child
version individually. A source tag alone is insufficient proof of publication.
The historical v0.1.0 tag points to 31c41649, while the 0.1.0 crate archives
record 0772b533. Preserve the historical records and use the archive provenance
when comparing published APIs.
