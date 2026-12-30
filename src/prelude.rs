//! Feature-gated module names and frequently used types.
#[cfg(feature = "bar")]
#[cfg_attr(docsrs, doc(cfg(feature = "bar")))]
pub use crate::bar::{self, BarInterval, BarTime, BarVolume, OhlcBar, OhlcvBar};

#[cfg(feature = "drawdown")]
#[cfg_attr(docsrs, doc(cfg(feature = "drawdown")))]
pub use crate::drawdown::{self, Drawdown, DrawdownPoint, DrawdownWindow};

#[cfg(feature = "factor")]
#[cfg_attr(docsrs, doc(cfg(feature = "factor")))]
pub use crate::factor::{self, FactorExposure, FactorLoading, FactorModelName, FactorName};

#[cfg(feature = "market-price")]
#[cfg_attr(docsrs, doc(cfg(feature = "market-price")))]
pub use crate::market_price::{self, MarketPrice, PriceKind, PriceQuote};

#[cfg(feature = "portfolio-weight")]
#[cfg_attr(docsrs, doc(cfg(feature = "portfolio-weight")))]
pub use crate::portfolio_weight::{self, AssetWeight, PortfolioWeight, WeightSet};

#[cfg(feature = "price-series")]
#[cfg_attr(docsrs, doc(cfg(feature = "price-series")))]
pub use crate::price_series::{self, PricePoint, PriceSeries, SeriesName};

#[cfg(feature = "return")]
#[cfg_attr(docsrs, doc(cfg(feature = "return")))]
pub use crate::return_::{self, LogReturn, ReturnKind, ReturnValue, SimpleReturn};

#[cfg(feature = "risk")]
#[cfg_attr(docsrs, doc(cfg(feature = "risk")))]
pub use crate::risk::{self, RiskBudget, RiskLevel, RiskLimit, RiskMeasure};

#[cfg(feature = "signal-score")]
#[cfg_attr(docsrs, doc(cfg(feature = "signal-score")))]
pub use crate::signal_score::{self, SignalDirection, SignalName, SignalScore, SignalStrength};

#[cfg(feature = "tick")]
#[cfg_attr(docsrs, doc(cfg(feature = "tick")))]
pub use crate::tick::{self, QuoteTick, Tick, TickKind, TradeTick};

#[cfg(feature = "volatility")]
#[cfg_attr(docsrs, doc(cfg(feature = "volatility")))]
pub use crate::volatility::{self, Volatility, VolatilityKind, VolatilityWindow};
