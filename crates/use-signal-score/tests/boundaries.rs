use use_signal_score::prelude::*;

#[test]
fn rejects_nonfinite_inputs() -> Result<(), Box<dyn std::error::Error>> {
    for x in [f64::NAN, f64::INFINITY, f64::NEG_INFINITY] {
        assert!(SignalScore::new(SignalName::new("score")?, x).is_err());
    }
    Ok(())
}
