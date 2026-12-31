# use-quant

[![Crates.io](https://img.shields.io/crates/v/use-quant.svg)](https://crates.io/crates/use-quant)
[![Documentation](https://docs.rs/use-quant/badge.svg?version=0.2.0-beta.2)](https://docs.rs/use-quant/0.2.0-beta.2)
[![CI](https://github.com/RustUse/use-quant/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/RustUse/use-quant/actions/workflows/ci.yml)
[![CodeQL](https://github.com/RustUse/use-quant/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/RustUse/use-quant/actions/workflows/codeql.yml)
[![Trivy](https://github.com/RustUse/use-quant/actions/workflows/trivy.yml/badge.svg?branch=main)](https://github.com/RustUse/use-quant/actions/workflows/trivy.yml)
[![MSRV](https://img.shields.io/badge/MSRV-1.95.0-blue.svg)](https://www.rust-lang.org)
[![License](https://img.shields.io/crates/l/use-quant.svg)](https://github.com/RustUse/use-quant#license)

RustUse is "Composable sets of primitive Rust utility crates for fellow crustaceans."

`use-quant` is a primitive quantitative finance vocabulary set. It provides small, composable Rust primitives for market prices, returns, bars, ticks, price series, volatility, drawdowns, portfolio weights, factors, signal scores, and risk vocabulary.

`use-quant` is a thin facade over focused child crates. Most implementation lives in the focused crates under `crates/*`; the root package provides one dependency and one import surface for users who want the whole quantitative vocabulary set available through feature-gated modules.

`use-quant` is not a trading bot, broker API, backtesting framework, charting library, market data provider, financial advisor, portfolio manager, strategy engine, risk platform, finance system, or accounting system.

## Boundary

`use-quant` owns quantitative finance and market-analysis primitives: prices, returns, bars, ticks, price series, volatility, drawdowns, portfolio weights, factors, signal scores, and risk-measure vocabulary.

`use-finance`, if created later, should own business and accounting concepts such as money, accounts, transactions, invoices, payments, ledgers, and balances.

This workspace describes quantitative finance concepts. It does not trade, fetch live data, advise, backtest, optimize, execute orders, or manage accounts.

## Crates

| Crate                  | Purpose                                                       |
| ---------------------- | ------------------------------------------------------------- |
| `use-quant`            | Thin facade over the focused quantitative vocabulary crates.  |
| `use-market-price`     | Market price values, price kinds, and price quotes.           |
| `use-return`           | Simple, log, and descriptive return values.                   |
| `use-bar`              | OHLC and OHLCV bar vocabulary.                                |
| `use-tick`             | Trade, quote, bid, ask, and tick vocabulary.                  |
| `use-price-series`     | Ordered price points and lightweight price series.            |
| `use-volatility`       | Volatility values, kinds, windows, and small realized helper. |
| `use-drawdown`         | Drawdown values, points, windows, and small max helper.       |
| `use-portfolio-weight` | Asset weights and deterministic weight sets.                  |
| `use-factor`           | Factor names, exposures, loadings, and model names.           |
| `use-signal-score`     | Signal names, scores, directions, and strengths.              |
| `use-risk`             | Risk measure, level, limit, and budget vocabulary.            |

## Features

The facade modules are feature-gated and re-export the focused child crates.

| Feature            | Module             | Re-exported crate      |
| ------------------ | ------------------ | ---------------------- |
| `market-price`     | `market_price`     | `use-market-price`     |
| `return`           | `return_`          | `use-return`           |
| `bar`              | `bar`              | `use-bar`              |
| `tick`             | `tick`             | `use-tick`             |
| `price-series`     | `price_series`     | `use-price-series`     |
| `volatility`       | `volatility`       | `use-volatility`       |
| `drawdown`         | `drawdown`         | `use-drawdown`         |
| `portfolio-weight` | `portfolio_weight` | `use-portfolio-weight` |
| `factor`           | `factor`           | `use-factor`           |
| `signal-score`     | `signal_score`     | `use-signal-score`     |
| `risk`             | `risk`             | `use-risk`             |

These examples use [use-quant 0.2.0-beta.2](https://crates.io/crates/use-quant/0.2.0-beta.2).
This prerelease raises the minimum versions of `use-return` and
`use-price-series` to 0.2.1. The other nine children remain at 0.2.0.

Enable everything with:

```toml
[dependencies]
use-quant = { version = "=0.2.0-beta.2", features = ["full"] }
```

Or enable only the primitive areas needed by your crate:

```toml
[dependencies]
use-quant = { version = "=0.2.0-beta.2", features = ["market-price", "return", "price-series"] }
```

The default feature set is empty. `bar` and `tick` also enable `market-price`.
`price-series` enables both `market-price` and `return`. These expose the types
used by the child APIs. The prelude provides both modules and common types.

## Example

With the `price-series` and `volatility` features, three prices give two returns.
The sample standard deviation uses a denominator of `n - 1` and has the same
time scale as the input returns.

```rust
# #[cfg(all(feature = "price-series", feature = "volatility"))]
# {
use use_quant::prelude::{MarketPrice, PricePoint, PriceSeries, Volatility};

let mut prices = PriceSeries::new();
for price in [100.0, 105.0, 102.0] {
    prices.push(PricePoint::new(MarketPrice::new(price)?));
}
let returns: Vec<_> = prices.adjacent_simple_returns()?
    .into_iter().map(|r| r.value()).collect();
let sigma = Volatility::sample_from_returns(&returns)?;
assert!(sigma.value() > 0.0);
# }
# Ok::<(), Box<dyn std::error::Error>>(())
```

A single return is insufficient to estimate sample volatility. Handle that error
explicitly. A simple return may end at zero, while a log return needs two
strictly positive prices. Drawdown is expressed as a nonpositive fraction.
Portfolio weights allow short positions and leverage.

The [workspace example](https://github.com/RustUse/use-quant/blob/main/examples/price_series_metrics.rs) also shows how to
compute volatility from logarithmic returns with `adjacent_log_returns()`.
This method requires use-price-series 0.2.1 and uses the existing `price-series` feature.

The `return` feature with use-return 0.2.1 provides
`SimpleReturn::to_log()` and `LogReturn::to_simple()`. A simple return must
exceed −100% to have a finite log return. Run the
[conversion example](https://github.com/RustUse/use-quant/blob/main/examples/price_to_return.rs)
with `cargo run --example price_to_return --features market-price,return`.

## Scope

Use the facade when one dependency and one import surface are useful. Use focused crates directly when a library only needs one primitive area.

Business and accounting concepts belong in a possible future `use-finance` set.

## Repository Layout

```text
use-quant/
  Cargo.toml
  README.md
  src/
    lib.rs
    prelude.rs
  examples/
  crates/
    use-bar/
    use-drawdown/
    use-factor/
    use-market-price/
    use-portfolio-weight/
    use-price-series/
    use-return/
    use-risk/
    use-signal-score/
    use-tick/
    use-volatility/
```

The repository root is the `use-quant` facade package and workspace root. Child crates live under `crates/*`.

## Migration

See [the changelog](CHANGELOG.md) for public API changes from 0.1.0.

## Related Sets

- `use-math`
- `use-stats`
- `use-time`
- `use-data`
- `use-measure`
- `use-validate`

## License

Licensed under either of the following, at your option:

- Apache License, Version 2.0, in `LICENSE-APACHE`
- MIT license, in `LICENSE-MIT`
