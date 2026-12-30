use use_return::{LogReturn, ReturnError, SimpleReturn};

#[test]
fn converts_gains_and_losses_in_both_directions() -> Result<(), ReturnError> {
    for (simple, log) in [
        (1.0, std::f64::consts::LN_2),
        (-0.5, -std::f64::consts::LN_2),
    ] {
        let simple = SimpleReturn::new(simple)?;
        let log = LogReturn::new(log)?;
        assert!((simple.to_log()?.value() - log.value()).abs() < 1e-15);
        assert!((log.to_simple()?.value() - simple.value()).abs() < 1e-15);
        assert!((simple.to_log()?.to_simple()?.value() - simple.value()).abs() < 1e-15);
        assert!((log.to_simple()?.to_log()?.value() - log.value()).abs() < 1e-15);
    }
    Ok(())
}

#[test]
fn preserves_small_changes_and_signed_zero() -> Result<(), ReturnError> {
    for value in [-1e-20, 1e-20] {
        assert!((SimpleReturn::new(value)?.to_log()?.value() - value).abs() < 1e-35);
        assert!((LogReturn::new(value)?.to_simple()?.value() - value).abs() < 1e-35);
    }
    for zero in [0.0_f64, -0.0] {
        assert_eq!(
            SimpleReturn::new(zero)?.to_log()?.value().to_bits(),
            zero.to_bits()
        );
        assert_eq!(
            LogReturn::new(zero)?.to_simple()?.value().to_bits(),
            zero.to_bits()
        );
    }
    Ok(())
}

#[test]
fn log_conversion_requires_a_simple_return_above_minus_one() -> Result<(), ReturnError> {
    for value in [-1.0, (-1.0_f64).next_down(), f64::MIN] {
        assert_eq!(
            SimpleReturn::new(value)?.to_log(),
            Err(ReturnError::NonFiniteReturn)
        );
    }
    let above = SimpleReturn::new((-1.0_f64).next_up())?;
    // The next representable value above -1 is -1 + 2^(-53).
    let expected = -53.0 * std::f64::consts::LN_2;
    assert!((above.to_log()?.value() - expected).abs() < 1e-12);
    assert!(SimpleReturn::new(f64::MAX)?.to_log()?.value() > 700.0);
    Ok(())
}

#[test]
fn simple_conversion_handles_overflow_and_rounding_to_total_loss() -> Result<(), ReturnError> {
    assert!(LogReturn::new(700.0)?.to_simple()?.value() > 1e300);
    assert_eq!(
        LogReturn::new(1000.0)?.to_simple(),
        Err(ReturnError::NonFiniteReturn)
    );
    let rounded = LogReturn::new(-1000.0)?.to_simple()?;
    assert_eq!(rounded, SimpleReturn::new(-1.0)?);
    assert_eq!(rounded.to_log(), Err(ReturnError::NonFiniteReturn));
    Ok(())
}
