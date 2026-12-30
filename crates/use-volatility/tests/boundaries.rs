use use_volatility::prelude::*;

#[test]
fn sample_deviation_scales_without_squaring_extremes() -> Result<(), VolatilityError> {
    for exponent in -300..=300 {
        let x = 10.0_f64.powi(exponent);
        let sigma = Volatility::sample_from_returns(&[-x, x])?.value();
        assert!((sigma / x - std::f64::consts::SQRT_2).abs() < 1e-14);
    }
    let big = f64::MAX;
    assert_eq!(
        Volatility::sample_from_returns(&[big, big])?,
        Volatility::new(0.)?
    );
    assert!(Volatility::sample_from_returns(&[-big, big]).is_err());
    assert!(Volatility::sample_from_returns(&[-big, big, 0., 0.]).is_ok());
    assert!(Volatility::sample_from_returns(&[big, big.next_down()])?.value() > 0.);
    for data in [&[][..], &[1.], &[0., f64::NAN], &[0., f64::INFINITY]] {
        assert!(Volatility::sample_from_returns(data).is_err());
    }
    Ok(())
}
