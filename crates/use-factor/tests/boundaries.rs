use use_factor::prelude::*;

#[test]
fn rejects_nonfinite_inputs() -> Result<(), Box<dyn std::error::Error>> {
    for x in [f64::NAN, f64::INFINITY, f64::NEG_INFINITY] {
        assert!(FactorExposure::new(FactorName::new("value")?, x).is_err());
    }
    Ok(())
}
