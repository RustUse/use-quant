use use_market_price::MarketPrice;
use use_price_series::prelude::*;
use use_return::{ReturnError, SimpleReturn};

fn series(values: &[f64]) -> Result<PriceSeries, use_market_price::MarketPriceError> {
    let mut prices = PriceSeries::new();
    for &value in values {
        prices.push(PricePoint::new(MarketPrice::new(value)?));
    }
    Ok(prices)
}

#[test]
fn short_series_and_zero_start() -> Result<(), Box<dyn std::error::Error>> {
    for prices in [PriceSeries::new(), series(&[0.])?] {
        assert!(prices.adjacent_simple_returns()?.is_empty());
        assert!(prices.adjacent_log_returns()?.is_empty());
    }
    let prices = series(&[0., 1.])?;
    let error = PriceSeriesError::Return(ReturnError::NonPositiveStartPrice);
    assert_eq!(prices.adjacent_simple_returns(), Err(error));
    assert_eq!(prices.adjacent_log_returns(), Err(error));
    Ok(())
}

#[test]
fn log_returns_reject_zero_at_the_first_affected_pair() -> Result<(), Box<dyn std::error::Error>> {
    let prices = series(&[1., 0.])?;
    assert_eq!(prices.adjacent_simple_returns()?, [SimpleReturn::new(-1.)?]);
    let error = PriceSeriesError::Return(ReturnError::NonPositiveEndPrice);
    assert_eq!(prices.adjacent_log_returns(), Err(error));
    let prices = series(&[1., 2., -0., 3.])?;
    assert_eq!(prices.adjacent_log_returns(), Err(error));
    Ok(())
}

#[test]
fn log_returns_follow_insertion_order() -> Result<(), Box<dyn std::error::Error>> {
    let returns = series(&[2., 4., 4., 1.])?.adjacent_log_returns()?;
    assert_eq!(returns.len(), 3);
    assert!((returns[0].value() - 2_f64.ln()).abs() < 1e-12);
    assert!(returns[1].value().abs() < f64::EPSILON);
    assert!((returns[2].value() - 0.25_f64.ln()).abs() < 1e-12);
    Ok(())
}

#[test]
fn log_returns_handle_tiny_moves_and_extreme_ratios() -> Result<(), Box<dyn std::error::Error>> {
    let next = 3.0_f64.next_up();
    let returns = series(&[3., next])?.adjacent_log_returns()?;
    assert!((returns[0].value() - (next - 3.) / 3.).abs() < 1e-30);

    let returns = series(&[1e-300, 1e300, 1e-300])?.adjacent_log_returns()?;
    let expected = 600. * std::f64::consts::LN_10;
    assert!((returns[0].value() - expected).abs() < 1e-12);
    assert!((returns[1].value() + expected).abs() < 1e-12);
    Ok(())
}
