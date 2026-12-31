# Changelog

## [0.2.0-beta.2](https://github.com/RustUse/use-quant/releases/tag/v0.2.0-beta.2) — 2026-12-31

- Published `use-return` and `use-price-series` 0.2.1. The facade now requires
  at least 0.2.1 for both optional dependencies. The series crate also requires
  `use-return` 0.2.1 or a compatible patch. The other nine children remain at
  0.2.0. Default features remain empty.
- Added `SimpleReturn::to_log()` and `LogReturn::to_simple()` to `use-return`
  and the facade's `return` feature. Both report non-finite results through
  `ReturnError::NonFiniteReturn`.
- Added `PriceSeries::adjacent_log_returns()` to `use-price-series` and the
  facade's `price-series` feature. Each adjacent pair requires two positive prices.

## 0.2.0-beta.1

The facade moves to the repository root. Change local path dependencies from
`crates/use-quant` to the checkout root. The eleven child crates target 0.2.0.
The published 0.1.0 facade already had empty defaults. Enable individual features
or `full`. Existing prelude type imports remain available alongside module names.
Bar, tick and series features now expose their prerequisite types.

### Breaking changes in use-bar

- Construct `OhlcvBar::new(bar, BarVolume::new(value)?)` without a trailing
  question mark on the outer constructor. Use `volume_value()` for the raw
  number, or `volume()` for the validated value. `from_values` is still fallible.
- Match `BarError::InvalidVolume(BarVolumeError::Invalid)` in place of
  `NegativeVolume` and `NonFiniteVolume`. Exhaustive matches must also handle
  `InvalidTime`. Rename `BarIntervalParseError` to `BarIntervalError`.
- `BarTime::new` continues to accept generic `AsRef<str>` inputs.
  Time labels and custom intervals now preserve surrounding whitespace.
  Trim first if using normalized labels as keys. Standard interval aliases
  include `1s`, `1m`, `1h`, `1d`, `1w` and `1mo`.

### Numerical behavior

Signed zero is valid for prices and volumes. Typical price avoids overflow.
Return and drawdown calculations preserve small changes. Log returns handle
extreme price ratios, sample volatility uses scaled deviations, and signed
portfolio totals retain small terms through nested cancellation by rounding
only the final sum.
