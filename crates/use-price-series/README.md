# use-price-series

Primitive ordered price-series vocabulary for `RustUse` quantitative crates.

`use-price-series` stores price points in insertion order and computes returns between consecutive points.

## Install

Version 0.2.1 is the release candidate. The first example also works with 0.2.0.

```toml
[dependencies]
use-price-series = "0.2.1"
use-market-price = "0.2.0"
```

## Example

```rust
use use_market_price::MarketPrice;
use use_price_series::{PricePoint, PriceSeries};

let mut series = PriceSeries::new();
series.push(PricePoint::new(MarketPrice::new(100.0)?));
series.push(PricePoint::new(MarketPrice::new(105.0)?));

let returns = series.adjacent_simple_returns()?;

assert_eq!(series.len(), 2);
assert!((returns[0].value() - 0.05).abs() < 1.0e-12);
# Ok::<(), Box<dyn std::error::Error>>(())
```

## Logarithmic returns (0.2.1)

`adjacent_log_returns()` computes `ln(end / start)` for
each pair. Both prices must be strictly positive. A zero ending price gives
a simple return of −100% but makes the log return undefined. The method
stops at the first invalid pair. Fewer than two points give an empty vector.

```rust
use use_market_price::MarketPrice;
use use_price_series::{PricePoint, PriceSeries};

let series = PriceSeries::from_points([
    PricePoint::new(MarketPrice::new(100.0)?),
    PricePoint::new(MarketPrice::new(105.0)?),
]);
let logs = series.adjacent_log_returns()?;
assert!((logs[0].value() - 1.05_f64.ln()).abs() < 1.0e-12);
# Ok::<(), Box<dyn std::error::Error>>(())
```

## Scope

Use this crate for small ordered price collections. It does not implement dataframe behavior, time-series databases, indicators, or data fetching.

## License

Licensed under either MIT or Apache-2.0.
