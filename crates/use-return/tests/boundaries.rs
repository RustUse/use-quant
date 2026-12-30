use use_return::prelude::*;

#[test]
fn extreme_ratios_and_zero_endpoints() -> Result<(), ReturnError> {
    let expected = 600.0 * std::f64::consts::LN_10;
    for (a, b, target) in [(1e-300, 1e300, expected), (1e300, 1e-300, -expected)] {
        assert!((LogReturn::from_prices(a, b)?.value() - target).abs() < 1e-12);
    }
    let next = 3.0_f64.next_up();
    let delta = (next - 3.0) / 3.0;
    assert!((SimpleReturn::from_prices(3., next)?.value() - delta).abs() < 1e-30);
    assert!((LogReturn::from_prices(3., next)?.value() - delta).abs() < 1e-30);
    assert_eq!(SimpleReturn::from_prices(1., 0.)?, SimpleReturn::new(-1.)?);
    assert_eq!(
        LogReturn::from_prices(1., 0.),
        Err(ReturnError::NonPositiveEndPrice)
    );
    for x in [0., -1., f64::NAN, f64::INFINITY] {
        assert!(SimpleReturn::from_prices(x, 1.).is_err());
        assert!(LogReturn::from_prices(x, 1.).is_err());
    }
    Ok(())
}
