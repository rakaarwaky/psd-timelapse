//! Unit tests for `psd-compositor` taxonomy VO modules (extracted from `src/taxonomy_*.rs`).

mod compositor_cache_vo {
    use psd_shared::taxonomy_common_vo::as_float;

    #[test]
    fn as_float_falls_back_to_default() {
        assert_eq!(as_float(None, 1.5), 1.5);
        let json = serde_json::json!({"x": 2});
        assert_eq!(as_float(json.get("x"), 1.5), 2.0);
    }
}

// --- End of previously-applied dead-API test removal ---
