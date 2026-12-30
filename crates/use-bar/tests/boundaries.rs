use use_bar::prelude::*;

#[test]
fn signed_zero_and_extreme_prices() -> Result<(), Box<dyn std::error::Error>> {
    for (open, close) in [(-0., 0.), (0., -0.)] {
        let b = OhlcvBar::from_values("t".parse()?, BarInterval::Day, open, 0., 0., close, -0.)?;
        assert!(b.is_flat() && !b.is_up() && !b.is_down());
        assert!(!b.volume().is_nonzero());
    }
    for x in [f64::from_bits(1), 1e308, f64::MAX] {
        let b = OhlcBar::from_values("t".parse()?, BarInterval::Day, x, x, x, x)?;
        assert_eq!(b.typical_price()?, b.close());
    }
    Ok(())
}

#[test]
fn generic_borrowed_labels_remain_accepted() -> Result<(), BarTimeError> {
    fn from_label(label: impl AsRef<str>) -> Result<BarTime, BarTimeError> {
        BarTime::new(label)
    }

    assert_eq!(from_label("  open  ")?.as_str(), "  open  ");
    assert_eq!(from_label("  "), Err(BarTimeError::Empty));
    Ok(())
}
