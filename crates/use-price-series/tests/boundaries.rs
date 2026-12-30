use use_price_series::prelude::*;

#[test]
fn short_series_and_zero_start() -> Result<(), Box<dyn std::error::Error>> {
    let mut prices = PriceSeries::new();
    assert!(prices.adjacent_simple_returns()?.is_empty());
    prices.push(PricePoint::new(use_market_price::MarketPrice::new(0.)?));
    assert!(prices.adjacent_simple_returns()?.is_empty());
    prices.push(PricePoint::new(use_market_price::MarketPrice::new(1.)?));
    assert_eq!(
        prices.adjacent_simple_returns(),
        Err(PriceSeriesError::Return(
            use_return::ReturnError::NonPositiveStartPrice
        ))
    );
    Ok(())
}
