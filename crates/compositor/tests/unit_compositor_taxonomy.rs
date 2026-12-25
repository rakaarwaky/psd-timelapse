//! Unit tests for `psd-compositor` taxonomy VO modules (extracted from `src/taxonomy_*.rs`).

mod design_mockup_vo {
    use std::path::{Path, PathBuf};

    use psd_compositor::taxonomy_design_mockup_vo::texture_path_for;

    #[test]
    fn texture_path_uses_layer_id() {
        assert_eq!(
            texture_path_for(Path::new("/tmp/tex"), "layer_3"),
            PathBuf::from("/tmp/tex/layer_3.png")
        );
    }
}
