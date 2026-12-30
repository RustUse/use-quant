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
