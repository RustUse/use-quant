use use_drawdown::prelude::*;

#[test]
fn empty_series_new_peaks_and_total_loss() -> Result<(), DrawdownError> {
    assert_eq!(
        Drawdown::maximum_from_values(&[]),
        Err(DrawdownError::EmptySeries)
    );
    assert_eq!(
        Drawdown::maximum_from_values(&[0.]),
        Err(DrawdownError::InvalidPeak)
    );
    assert_eq!(
        Drawdown::maximum_from_values(&[1., 2., 0., 3.])?,
        Drawdown::new(-1.)?
    );
    assert_eq!(
        Drawdown::maximum_from_values(&[1., 2., 3.])?,
        Drawdown::new(0.)?
    );
    assert!(Drawdown::maximum_from_values(&[1., f64::NAN]).is_err());
    Ok(())
}
