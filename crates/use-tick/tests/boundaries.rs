use use_tick::prelude::*;

#[test]
fn rejects_nonfinite_inputs() -> Result<(), Box<dyn std::error::Error>> {
    for x in [f64::NAN, f64::INFINITY, f64::NEG_INFINITY] {
        assert!(
            TradeTick::new(use_market_price::MarketPrice::new(1.)?)
                .with_size(x)
                .is_err()
        );
    }
    Ok(())
}
