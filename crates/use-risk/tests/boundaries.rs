use use_risk::prelude::*;

#[test]
fn rejects_negative_and_nonfinite_inputs() {
    for x in [-1., f64::NAN, f64::INFINITY, f64::NEG_INFINITY] {
        assert!(RiskLimit::new(RiskMeasure::Exposure, x).is_err());
    }
}
