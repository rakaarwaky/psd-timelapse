//! Cross-feature path value objects shared by scripting, compositor, and animator.

/// Define a newtype path value object with the shared path VO API surface:
/// `new`, `Display`, `From<&str|String|PathBuf|&Path>`, and `AsRef<Path>`.
macro_rules! path_vo {
    (
        $(#[$meta:meta])*
        pub struct $name:ident
    ) => {
        $(#[$meta])*
        #[derive(
            Debug,
            Clone,
            Default,
            PartialEq,
            Eq,
            Hash,
            serde::Serialize,
            serde::Deserialize,
        )]
        pub struct $name {
            /// Path string.
            pub value: String,
        }

        impl $name {
            /// Construct a value object from any string-like value.
            #[must_use]
            pub fn new(value: impl Into<String>) -> Self {
                Self {
                    value: value.into(),
                }
            }
        }

        impl std::fmt::Display for $name {
            fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
                f.write_str(&self.value)
            }
        }

        impl From<&str> for $name {
            fn from(value: &str) -> Self {
                Self::new(value)
            }
        }

        impl From<String> for $name {
            fn from(value: String) -> Self {
                Self::new(value)
            }
        }

        impl From<std::path::PathBuf> for $name {
            fn from(value: std::path::PathBuf) -> Self {
                Self::new(value.to_string_lossy().into_owned())
            }
        }

        impl From<&std::path::Path> for $name {
            fn from(value: &std::path::Path) -> Self {
                Self::new(value.to_string_lossy().into_owned())
            }
        }

        impl AsRef<std::path::Path> for $name {
            fn as_ref(&self) -> &std::path::Path {
                std::path::Path::new(&self.value)
            }
        }
    };
}

pub(crate) use path_vo;

path_vo! {
    /// Absolute path to a PSD file.
    pub struct PsdFilePathVO
}

path_vo! {
    /// Filesystem path where a render manifest is written.
    pub struct ManifestPathVO
}
