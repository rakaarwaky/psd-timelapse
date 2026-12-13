use psd_shared::{
    CommonDomainError, ConfigurationError, DomainValidationError, Duration, FilePath,
    PipelineCancelledError, PipelineStage, PipelineStateError, PipelineTimeoutError,
    ResourceConflictError, ResourceNotFoundError,
};

#[test]
fn common_domain_error_variants_and_conversions() {
    let cfg: CommonDomainError = ConfigurationError::new("bad crf").into();
    assert!(cfg.to_string().contains("bad crf"));

    let val: CommonDomainError = DomainValidationError::new("invalid opacity").into();
    assert!(val.to_string().contains("invalid opacity"));

    let missing_plain = ResourceNotFoundError::new("missing asset");
    assert_eq!(missing_plain.path, None);
    assert_eq!(missing_plain.to_string(), "missing asset");

    let missing = ResourceNotFoundError::with_path("missing psd", "/a/b.psd");
    assert_eq!(missing.path, Some(FilePath::new("/a/b.psd")));
    assert_eq!(missing.to_string(), "missing psd (/a/b.psd)");
    let wrapped_missing: CommonDomainError = missing.into();
    assert!(
        wrapped_missing
            .to_string()
            .contains("missing psd (/a/b.psd)")
    );

    let conflict: CommonDomainError = ResourceConflictError::new("job active").into();
    assert!(conflict.to_string().contains("job active"));

    let timeout_plain = PipelineTimeoutError::new("timed out");
    assert_eq!(timeout_plain.timeout, None);
    assert_eq!(timeout_plain.to_string(), "timed out");

    let timeout = PipelineTimeoutError::with_duration("timed out", Duration::from_seconds(30.0));
    assert_eq!(timeout.timeout, Some(Duration::from_seconds(30.0)));
    assert_eq!(timeout.to_string(), "timed out (30s)");
    let wrapped_timeout: CommonDomainError = timeout.into();
    assert!(wrapped_timeout.to_string().contains("timed out (30s)"));
}

#[test]
fn pipeline_state_errors_capture_optional_stage() {
    let state_plain = PipelineStateError::new("invalid state");
    assert_eq!(state_plain.stage, None);
    assert_eq!(state_plain.to_string(), "invalid state");

    let state_err = PipelineStateError::at_stage("cannot transition", PipelineStage::Encoding);
    assert_eq!(state_err.stage, Some(PipelineStage::Encoding));
    assert_eq!(state_err.to_string(), "cannot transition [stage: encoding]");
    let wrapped_state: CommonDomainError = state_err.into();
    assert!(
        wrapped_state
            .to_string()
            .contains("cannot transition [stage: encoding]")
    );

    let cancelled = PipelineCancelledError::at_stage("user cancelled", PipelineStage::Compositing);
    assert_eq!(cancelled.stage, Some(PipelineStage::Compositing));
    assert_eq!(cancelled.to_string(), "user cancelled [stage: compositing]");
    let wrapped_cancelled: CommonDomainError = cancelled.into();
    assert!(
        wrapped_cancelled
            .to_string()
            .contains("user cancelled [stage: compositing]")
    );

    let cancelled_plain = PipelineCancelledError::new("aborted");
    assert_eq!(cancelled_plain.stage, None);
    assert_eq!(cancelled_plain.to_string(), "aborted");
}
