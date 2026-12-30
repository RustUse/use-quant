use use_market_price::prelude::*;

#[test]
fn rejects_negative_and_nonfinite_inputs() {
    for x in [-1., f64::NAN, f64::INFINITY, f64::NEG_INFINITY] {
        assert!(MarketPrice::new(x).is_err());
    }
}
