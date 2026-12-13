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

    let missing = ResourceNotFoundError::with_path("missing psd", FilePath::new("/a/b.psd"));
    assert_eq!(missing.path, Some(FilePath::new("/a/b.psd")));
    let wrapped_missing: CommonDomainError = missing.into();
    assert!(wrapped_missing.to_string().contains("missing psd"));

    let conflict: CommonDomainError = ResourceConflictError::new("job active").into();
    assert!(conflict.to_string().contains("job active"));

    let timeout = PipelineTimeoutError::with_duration("timed out", Duration::from_seconds(30.0));
    assert_eq!(timeout.timeout, Some(Duration::from_seconds(30.0)));
    let wrapped_timeout: CommonDomainError = timeout.into();
    assert!(wrapped_timeout.to_string().contains("timed out"));
}

#[test]
fn pipeline_state_errors_capture_optional_stage() {
    let state_err = PipelineStateError::new("cannot transition", Some(PipelineStage::Encoding));
    assert_eq!(state_err.stage, Some(PipelineStage::Encoding));
    assert_eq!(state_err.to_string(), "cannot transition");

    let cancelled = PipelineCancelledError::at_stage("user cancelled", PipelineStage::Compositing);
    assert_eq!(cancelled.stage, Some(PipelineStage::Compositing));
    assert_eq!(cancelled.to_string(), "user cancelled");

    let cancelled_plain = PipelineCancelledError::new("aborted");
    assert_eq!(cancelled_plain.stage, None);
}
