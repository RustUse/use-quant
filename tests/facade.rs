//! Downstream imports must work with the smallest applicable feature set.
#[cfg(feature = "price-series")]
#[test]
fn series_exposes_its_input_and_output_types() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{MarketPrice, PricePoint, SimpleReturn, price_series};
    let series = price_series::PriceSeries::from_points([
        PricePoint::new(MarketPrice::new(8.0)?),
        PricePoint::new(MarketPrice::new(10.0)?),
    ]);
    let returns: Vec<SimpleReturn> = series.adjacent_simple_returns()?;
    assert_eq!(returns, [SimpleReturn::new(0.25)?]);
    Ok(())
}

#[cfg(feature = "bar")]
#[test]
fn validated_bar_parts_compose() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{BarInterval, BarTime, BarVolume, MarketPrice, OhlcBar, bar};
    let time: BarTime = "open".parse()?;
    assert_eq!(time.as_ref(), "open");
    let price = MarketPrice::new(10.0)?;
    let ohlc = OhlcBar::new(time, BarInterval::Day, price, price, price, price)?;
    let candle = bar::OhlcvBar::new(ohlc, BarVolume::new(12.0)?);
    assert!(candle.is_flat());
    assert_eq!(candle.close(), price);
    Ok(())
}

#[cfg(feature = "tick")]
#[test]
fn tick_exposes_price() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{MarketPrice, TradeTick};
    let price = MarketPrice::new(100.0)?;
    assert_eq!(TradeTick::new(price).tick().price(), price);
    Ok(())
}
