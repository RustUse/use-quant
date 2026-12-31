# use-return

Primitive quantitative return vocabulary for `RustUse`.

`use-return` stores finite `f64` return values and provides tiny helpers for simple and log returns from start/end prices.

## Install

Version 0.2.1 is the release candidate. The first example also works with 0.2.0.

```toml
[dependencies]
use-return = "0.2.1"
```

## Example

```rust
use use_return::{LogReturn, ReturnKind, SimpleReturn};

let simple = SimpleReturn::from_prices(100.0, 105.0)?;
let log = LogReturn::from_prices(100.0, 105.0)?;
let kind: ReturnKind = "simple".parse()?;

assert!((simple.value() - 0.05).abs() < 1.0e-12);
assert!(log.value() > 0.0);
assert_eq!(kind.to_string(), "simple");
# Ok::<(), Box<dyn std::error::Error>>(())
```

## Converting returns (0.2.1)

Use `to_log()` for `ln(1 + r)` and `to_simple()` for `exp(r) - 1`. Both
methods preserve small changes near zero.

```rust
use use_return::{ReturnError, SimpleReturn};

let simple = SimpleReturn::new(0.05)?;
let log = simple.to_log()?;
assert!((log.value() - 1.05_f64.ln()).abs() < 1e-12);
assert!((log.to_simple()?.value() - simple.value()).abs() < 1e-12);
# Ok::<(), ReturnError>(())
```

`to_log()` returns `ReturnError::NonFiniteReturn` for simple returns at or
below −100%. `to_simple()` returns the same error if the result overflows `f64`.

Very negative log returns can round to exactly `-1.0` as simple returns.
If you have the original positive prices, use `LogReturn::from_prices`
directly to avoid losing that information.

## Scope

Use this crate for return values and obvious price-to-return calculations. It does not implement performance analytics, fee/tax accounting, advice, or strategy logic.

## License

Licensed under either MIT or Apache-2.0.
