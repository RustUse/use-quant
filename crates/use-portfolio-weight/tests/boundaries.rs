use use_portfolio_weight::prelude::*;

fn set(values: &[f64]) -> Result<WeightSet, PortfolioWeightError> {
    let mut weights = WeightSet::new();
    for (i, &x) in values.iter().enumerate() {
        weights.insert(AssetWeight::new(i.to_string(), PortfolioWeight::new(x)?)?)?;
    }
    Ok(weights)
}

#[test]
fn finite_totals_survive_cancellation() -> Result<(), PortfolioWeightError> {
    let m = f64::MAX;
    for values in [&[1e16, 1., -1e16][..], &[m, m, 1., -m, -m]] {
        assert!(set(values)?.is_approximately_fully_invested(0.)?);
    }
    assert!(set(&[m, m])?.sum().is_infinite());
    assert!(!set(&[])?.is_approximately_fully_invested(0.)?);
    assert!(
        set(&[1.])?
            .is_approximately_fully_invested(f64::NAN)
            .is_err()
    );
    Ok(())
}

#[test]
fn nested_cancellation_preserves_the_smallest_terms() -> Result<(), PortfolioWeightError> {
    // Every permutation represents the same portfolio in a different asset-id order.
    fn check_order(xs: &mut [f64], start: usize) -> Result<(), PortfolioWeightError> {
        if start == xs.len() {
            let weights = set(xs)?;
            assert_eq!(weights.sum().to_bits(), 1.0_f64.to_bits(), "{xs:?}");
            assert!(weights.is_approximately_fully_invested(0.0)?);
        } else {
            for i in start..xs.len() {
                xs.swap(start, i);
                check_order(xs, start + 1)?;
                xs.swap(start, i);
            }
        }
        Ok(())
    }

    check_order(&mut [1e100, 1e16, 1., -1e16, -1e100], 0)?;
    let m = f64::MAX;
    let tiny = f64::from_bits(1);
    for x in [tiny, -tiny, 1.0, -1.0] {
        assert_eq!(
            set(&[m, m, 1e100, x, -1e100, -m, -m])?.sum().to_bits(),
            x.to_bits()
        );
    }
    Ok(())
}

#[test]
fn final_rounding_handles_ties_subnormals_and_overflow() -> Result<(), PortfolioWeightError> {
    let half = f64::EPSILON / 2.;
    let tiny = f64::from_bits(1);
    let max = f64::MAX;
    for (values, expected) in [
        (&[1., half][..], 1.),
        (&[1., half, tiny], 1.0_f64.next_up()),
        (&[1.0_f64.next_up(), half], 1.0_f64.next_up().next_up()),
        (&[1., -1., tiny, tiny], tiny + tiny),
        (&[f64::MIN_POSITIVE, -tiny], f64::MIN_POSITIVE.next_down()),
        (&[max, max, -max], max),
        (&[max, 2.0_f64.powi(970)], f64::INFINITY),
        (&[max, 2.0_f64.powi(970), -tiny], max),
    ] {
        for sign in [1., -1.] {
            let signed: Vec<_> = values.iter().map(|x| x * sign).collect();
            assert_eq!(set(&signed)?.sum().to_bits(), (expected * sign).to_bits());
        }
    }
    Ok(())
}
