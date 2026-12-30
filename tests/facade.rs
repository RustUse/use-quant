//! Downstream imports must work with the smallest applicable feature set.

// SemVer checks on the defining crate can miss a removed cross-crate re-export.
#[cfg(feature = "full")]
#[test]
fn full_prelude_preserves_public_types() {
    use std::any::TypeId;
    use use_quant::prelude;

    macro_rules! check_exports {
        ($module:ident, $($name:ident),+ $(,)?) => {
            $(
                let expected = TypeId::of::<use_quant::$module::$name>();
                assert_eq!(TypeId::of::<prelude::$name>(), expected);
                assert_eq!(TypeId::of::<prelude::$module::$name>(), expected);
            )+
        };
    }

    check_exports!(bar, BarInterval, BarTime, BarVolume, OhlcBar, OhlcvBar);
    check_exports!(drawdown, Drawdown, DrawdownPoint, DrawdownWindow);
    check_exports!(
        factor,
        FactorExposure,
        FactorLoading,
        FactorModelName,
        FactorName
    );
    check_exports!(market_price, MarketPrice, PriceKind, PriceQuote);
    check_exports!(portfolio_weight, AssetWeight, PortfolioWeight, WeightSet);
    check_exports!(price_series, PricePoint, PriceSeries, SeriesName);
    check_exports!(return_, LogReturn, ReturnKind, ReturnValue, SimpleReturn);
    check_exports!(risk, RiskBudget, RiskLevel, RiskLimit, RiskMeasure);
    check_exports!(
        signal_score,
        SignalDirection,
        SignalName,
        SignalScore,
        SignalStrength
    );
    check_exports!(tick, QuoteTick, Tick, TickKind, TradeTick);
    check_exports!(volatility, Volatility, VolatilityKind, VolatilityWindow);
}

#[cfg(feature = "price-series")]
#[test]
fn feature_price_series() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{LogReturn, MarketPrice, PricePoint, SimpleReturn, price_series};
    let series = price_series::PriceSeries::from_points([
        PricePoint::new(MarketPrice::new(8.0)?),
        PricePoint::new(MarketPrice::new(10.0)?),
    ]);
    let returns: Vec<SimpleReturn> = series.adjacent_simple_returns()?;
    assert_eq!(returns, [SimpleReturn::new(0.25)?]);
    let logs: Vec<LogReturn> = series.adjacent_log_returns()?;
    assert_eq!(logs, [LogReturn::from_prices(8.0, 10.0)?]);
    Ok(())
}

#[cfg(feature = "bar")]
#[test]
fn feature_bar() -> Result<(), Box<dyn std::error::Error>> {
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
fn feature_tick() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{MarketPrice, TradeTick};
    let price = MarketPrice::new(100.0)?;
    assert_eq!(TradeTick::new(price).tick().price(), price);
    Ok(())
}

#[cfg(feature = "market-price")]
#[test]
fn feature_market_price() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{MarketPrice, PriceKind, market_price};
    let price = MarketPrice::new(12.5)?;
    let quote = market_price::PriceQuote::new(PriceKind::Close, price);
    assert_eq!(quote.price(), price);
    assert_eq!(quote.kind(), &PriceKind::Close);
    Ok(())
}

#[cfg(feature = "return")]
#[test]
fn feature_return() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{LogReturn, SimpleReturn, return_};
    let value = return_::SimpleReturn::from_prices(40., 30.)?;
    assert_eq!(value, SimpleReturn::new(-0.25)?);
    let log: LogReturn = value.to_log()?;
    assert!((log.value() - 0.75_f64.ln()).abs() < 1e-15);
    assert!((log.to_simple()?.value() - value.value()).abs() < 1e-15);
    assert!(return_::LogReturn::from_prices(40., 0.).is_err());
    Ok(())
}

#[cfg(feature = "drawdown")]
#[test]
fn feature_drawdown() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{Drawdown, drawdown};
    let loss = drawdown::Drawdown::maximum_from_values(&[80., 100., 75., 110.])?;
    assert_eq!(loss, Drawdown::new(-0.25)?);
    Ok(())
}

#[cfg(feature = "volatility")]
#[test]
fn feature_volatility() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{Volatility, volatility};
    let sigma = volatility::Volatility::sample_from_returns(&[-0.25, 0., 0.25])?;
    assert_eq!(sigma, Volatility::new(0.25)?);
    Ok(())
}

#[cfg(feature = "factor")]
#[test]
fn feature_factor() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{FactorName, factor};
    let exposure = factor::FactorExposure::new(FactorName::new("momentum")?, -0.5)?;
    assert_eq!(exposure.factor().as_str(), "momentum");
    assert!(exposure.value().is_sign_negative());
    Ok(())
}

#[cfg(feature = "risk")]
#[test]
fn feature_risk() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{RiskMeasure, risk};
    let budget = risk::RiskBudget::new(RiskMeasure::Volatility, 0.25)?;
    assert_eq!(budget.measure(), &RiskMeasure::Volatility);
    assert!(risk::RiskLimit::new(RiskMeasure::Volatility, -0.25).is_err());
    Ok(())
}

#[cfg(feature = "signal-score")]
#[test]
fn feature_signal_score() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{SignalDirection, SignalName, signal_score};
    let signal = signal_score::SignalScore::new(SignalName::new("quality")?, 0.5)?
        .with_direction(SignalDirection::Long);
    assert_eq!(signal.direction(), &SignalDirection::Long);
    assert_eq!(signal.name().as_str(), "quality");
    Ok(())
}

#[cfg(feature = "portfolio-weight")]
#[test]
fn feature_portfolio_weight() -> Result<(), Box<dyn std::error::Error>> {
    use use_quant::prelude::{AssetWeight, PortfolioWeight, portfolio_weight};
    let weights = portfolio_weight::WeightSet::from_asset_weights([
        AssetWeight::new("long", PortfolioWeight::new(1.25)?)?,
        AssetWeight::new("short", PortfolioWeight::new(-0.25)?)?,
    ])?;
    assert!(weights.is_approximately_fully_invested(0.)?);
    Ok(())
}
