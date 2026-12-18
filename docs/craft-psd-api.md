# craft-psd Public API — Audit
Generated from `craft-psd@8a50c7b04de063a68a90b14469a7c3a2d77d4a26` in `storytold/craft-libs`.
- Total public items: **512**
- Public modules: **51**
- Root types imported by `psd-timelapse`: **['BlendMode', 'LayerNode', 'LayerRecord', 'PsdFile', 'Rect']**
- **10/512 items used (~2.0%)**

## Legend
| Symbol | Meaning |
|---|---|
| `✓` | Used by `psd-timelapse` (name matches a root type it imports) |
| `—` | Not used |

## Modules (51 total)
| No. | Module | Item count | Items |
|---:|---|---:|---|
| 1 | `lib.rs` | 101 | `BlendMode` `BlendingRanges` `BlockData` `ChannelData` `ColorMode` `Compression` `Descriptor` `FileSource` `FloatImage` `GlobalLayerMask` `GrayImage` `GroupSpec` `Head` `HeadView` `Header` `ImageData` `ImageResource` `ImageResourceView` `Layer` `LayerFlags` `LayerInfo` `LayerInfoPlacement` `LayerMask` `LayerNode` `LayerRecord` `LayerSpec` `MaskData` `MaskParameters` `MaskSpec` `PixelData` `PlaneLayout` `Preview` `PsdBuilder` `PsdError` `PsdFile` `ReadAt` `RealMask` `Rect` `ResolutionInfo` `ResourceData` `ResourceIter` `Result` `RgbaImage` `RowDecoder` `SectionDivider` `SectionType` `Source` `Stored` `TaggedBlock` `Version` `VersionedDescriptor` `abr` `aco` `act` `adjust` `animation` `annotations` `ase` `asl` `atn` `blend` `builder` `channel_resources` `compression` `csh` `descriptor` `displace_map` `duotone` `engine_data` `error` `file` `filter_effects` `fixtures` `flat` `float` `grd` `guides` `hdr` `head` `header` `image_data` `layer` `merged` `metadata` `path` `patterns` `pixels` `preview` `resources` `rows` `shc` `slices` `smart` `source` `tagged` `tbr` `testgen` `text` `tiff` `tree` `unicode_names` |
| 2 | `atn` | 28 | `AtnAction` `AtnActionSpan` `AtnEvent` `AtnFile` `AtnItem` `AtnItemSpan` `AtnSetSpan` `MAX_ACTIONS` `MAX_ITEMS` `MAX_SETS` `MAX_SETS` `MAX_TOTAL_ACTIONS` `MAX_TOTAL_ACTIONS` `MAX_TOTAL_ITEMS` `MAX_TOTAL_ITEMS` `SpannedAtnArchive` `VERSION` `parse` `parse_sets` `parse_sets` `parse_sets_with_encoding` `parse_sets_with_encoding` `parse_sets_with_spans` `parse_sets_with_spans` `parse_with_encoding` `write` `write_sets` `write_sets` |
| 3 | `tiff` | 26 | `ByteOrder` `FILTER_MASK_DEFAULT` `IfdChannels` `ImageSourceData` `SIGNATURE` `SIGNATURE_PSB` `StrippedBlock` `TAG_IMAGE_RESOURCES` `TAG_IMAGE_SOURCE_DATA` `alpha_identifiers` `ids` `ifd_channel_resources` `interleaved_to_planar` `layer_info_key` `layered` `photoshop_layer_blocks` `planar_to_interleaved` `resources_from_bytes` `resources_to_bytes` `strip_foreign_order_blocks` `swap_plane` `transcode` `transcode_blocks` `transcode_blocks_after` `transcode_layer_info` `transcode_resources` |
| 4 | `descriptor` | 21 | `Class` `ClassRef` `Descriptor` `DescriptorView` `Id` `IdRef` `MAX_DEPTH` `ObjectArray` `ParseLimits` `ReferenceItem` `ReferenceRef` `ReferencesView` `STRING_IDS` `UnicodeRef` `UnicodeString` `Value` `ValueRef` `ValuesView` `VersionedDescriptor` `append_descriptor` `borrowed` |
| 5 | `smart` | 21 | `EmbeddedFileHeader` `LinkedFile` `LinkedRecord` `MAX_BAKE_PIXELS` `PlacedLayerOptions` `PlacedLayerOptions` `SmartObject` `Warp` `contains_linked_record` `copy_linked_record` `embedded_file_header` `encode_embedded_file` `file_type` `is_linked_layer_key` `iter_linked_records` `linked_files` `linked_records` `linked_uuids` `rebuild_linked_block` `select_linked_records` `square_to_quad` |
| 6 | `compression` | 15 | `Compression` `MAX_DECODED_BYTES` `PlaneLayout` `PlaneStream` `ZlibEncoder` `decode_planes` `encode_planes` `packbits` `predict` `read_rle_row_counts` `unpredict` `unpredict_with_scratch` `zip_compress` `zip_decompress` `zip_decompress_up_to` |
| 7 | `layer` | 15 | `BlendRange` `BlendingRanges` `CHANNEL_REAL_USER_MASK` `CHANNEL_TRANSPARENCY` `CHANNEL_USER_MASK` `ChannelData` `LayerFlags` `LayerInfo` `LayerMask` `LayerRecord` `MAX_LAYER_CHANNELS` `MaskData` `MaskParameters` `RealMask` `Rect` |
| 8 | `ase` | 14 | `AseColor` `AseEntry` `AseFile` `AseKind` `AseSwatch` `MAX_GROUPS` `MAX_NAME_UNITS` `MAX_SWATCHES` `SIGNATURE` `UNNAMED_GROUP` `UniqueNames` `parse` `sniff` `write` |
| 9 | `patterns` | 13 | `MAX_PAT_PATTERNS` `PatternBudget` `PatternMemory` `PsdPattern` `block_has_user_mask` `block_key` `mode_channels` `parse_pat_file` `parse_pattern_block` `parse_pattern_block_with` `pattern_block_memory` `write_pat_file` `write_pattern_block` |
| 10 | `resources` | 13 | `ImageResource` `ImageResourceView` `ResolutionInfo` `ResourceData` `ResourceIter` `Thumbnail` `VersionInfo` `decode_resource_name` `encode_legacy_name` `encode_resource_name` `ids` `unique_exif_xmp` `version_info_resource` |
| 11 | `abr` | 12 | `AbrFile` `AbrSample` `LegacyBrush` `LegacyTip` `MAX_BRUSHES` `MAX_EDGE` `MAX_FOLDER_DEPTH` `MAX_TOTAL_BYTES` `parse` `write_v12` `write_v6` `write_v6_folders` |
| 12 | `fixtures` | 11 | `Grid` `GridLayer` `LAYERED_20MP` `LAYOUT_150` `PSB_4GB` `PSB_CASES` `PSD_2GB` `PSD_MAX_FILE_BYTES` `PSD_MAX_SIDE` `Streamed` `sample` |
| 13 | `path` | 11 | `PathData` `PathRecord` `PsdKnot` `PsdSubpath` `RECORD_LEN` `VectorMaskBlock` `clipping_path_name` `clipping_path_resource` `f64_to_fixed` `fixed_to_f64` `selector` |
| 14 | `tagged` | 11 | `BlockData` `PSB_LONG_KEYS` `SectionDivider` `SectionType` `TaggedBlock` `append_layer_effects_data` `append_smart_object_data` `append_solid_color_data` `channel_restrictions` `channel_restrictions_data` `uses_long_length` |
| 15 | `text` | 11 | `MAX_BYTES` `TySh` `TypeLayer` `TypeLayerPrefix` `append_type_layer_data_with_zero_bounds` `envelope` `parse_tysh` `parse_tysh_text_prefix` `transform_is_safe` `translate_tysh` `write_tysh` |
| 16 | `animation` | 10 | `AnimationRecord` `AnimationResource` `FrameInfo` `FrameSet` `LayerFrameState` `LayerFrameStates` `frame_info` `frame_sets` `layer_frame_states` `parse_descriptor` |
| 17 | `duotone` | 10 | `ALTERNATE_DUOTONE_COLORS` `BLOCK_LEN` `ColorRecord` `DuotoneView` `InkCount` `InkRecord` `NO_COLOR` `alternate_color` `color_at` `write_block` |
| 18 | `testgen` | 10 | `Case` `MODES` `all_cases` `layered` `merged_only` `mode_channels` `mode_depths` `pattern_plane` `sample_descriptor` `small` |
| 19 | `aco` | 9 | `AcoColor` `AcoFile` `AcoSwatch` `MAX_NAME_UNITS` `MAX_SWATCHES` `parse` `sections_len` `space` `write` |
| 20 | `engine_data` | 9 | `ParseError` `TextStyle` `Value` `first_style` `minimal` `parse` `parse_lossy` `write` `write_bare` |
| 21 | `merged` | 9 | `ChannelRows` `ChannelRows` `EncodedRow` `EncodedRow` `EncodedRows` `EncodedRows` `Merged` `declared_dimensions` `unpackbits` |
| 22 | `pixels` | 9 | `GrayImage` `Layer` `RgbaImage` `f32_to_bytes` `plane_to_u8` `samples_f32` `samples_u16` `u16_to_bytes` `unpack_bits` |
| 23 | `guides` | 8 | `GUIDES_V2` `GUIDE_IDS` `GuideV1` `GuideV2` `header_v1` `ids_count` `parse_v1_prefix` `parse_v2` |
| 24 | `adjust` | 7 | `Adjustment` `brightness_contrast_block` `effects` `exposure_block` `hue_saturation_block` `levels_block` `solid_color` |
| 25 | `grd` | 7 | `GrdColor` `GrdGradient` `GrdStop` `MAX_GRADIENTS` `MAX_STOPS` `parse` `write` |
| 26 | `shc` | 7 | `MAX_CONTOURS` `MAX_NAME_UNITS` `MAX_POINTS` `ShcContour` `ShcPoint` `parse` `write` |
| 27 | `act` | 6 | `ActFile` `COLOR_COUNT` `PALETTE_LEN` `TRAILER_LEN` `parse` `write` |
| 28 | `annotations` | 6 | `Limits` `Record` `Text` `read` `write` `write_text` |
| 29 | `csh` | 6 | `CshShape` `MAX_FILE_BYTES` `MAX_NAME_UNITS` `MAX_RECORDS` `MAX_SHAPES` `parse` |
| 30 | `header` | 6 | `ColorMode` `Header` `MAX_CHANNELS` `MAX_DIMENSION` `Version` `row_bytes` |
| 31 | `metadata` | 6 | `MetadataItem` `layer_xmp` `parse_shmd` `put_layer_xmp` `take_layer_xmp` `write_shmd` |
| 32 | `tbr` | 6 | `MAX_BYTES` `Shortcut` `Tool` `ToolbarPreset` `read` `write` |
| 33 | `asl` | 5 | `AslFile` `AslStyle` `MAX_STYLES` `parse` `write` |
| 34 | `builder` | 5 | `GroupSpec` `LayerSpec` `MaskSpec` `PixelData` `PsdBuilder` |
| 35 | `channel_resources` | 5 | `AlternateSpotColor` `DisplayInfo` `alternate_spot_colors` `display_info` `pascal_names` |
| 36 | `displace_map` | 5 | `EmbeddedMap` `MAX_MAP_PIXELS` `parse_map` `write_map` `write_map_iter` |
| 37 | `float` | 5 | `DECODE_BUDGET` `FloatImage` `MAX_DECODE_PIXELS` `lab_to_srgb` `srgb_encode` |
| 38 | `hdr` | 5 | `EXTRA_KEY` `TONING_KEY` `color_mode_data_for_depth` `default_toning_data` `is_toning_data` |
| 39 | `source` | 4 | `FileSource` `ReadAt` `Source` `Stored` |
| 40 | `file` | 3 | `GlobalLayerMask` `LayerInfoPlacement` `PsdFile` |
| 41 | `filter_effects` | 3 | `EffectsPlane` `FilterEffects` `FilterEffectsItem` |
| 42 | `flat` | 3 | `Metadata` `Samples` `write` |
| 43 | `head` | 3 | `Head` `HeadView` `sniff` |
| 44 | `slices` | 3 | `SLICES` `SliceRecord` `SlicesResource` |
| 45 | `error` | 2 | `PsdError` `Result` |
| 46 | `unicode_names` | 2 | `records` `write` |
| 47 | `blend` | 1 | `BlendMode` |
| 48 | `image_data` | 1 | `ImageData` |
| 49 | `preview` | 1 | `Preview` |
| 50 | `rows` | 1 | `RowDecoder` |
| 51 | `tree` | 1 | `LayerNode` |

## All items per module
### `lib.rs` (101 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `mod` | `abr` | `lib.rs:52` |  |
| — | `mod` | `aco` | `lib.rs:53` |  |
| — | `mod` | `act` | `lib.rs:54` |  |
| — | `mod` | `adjust` | `lib.rs:55` |  |
| — | `mod` | `animation` | `lib.rs:56` |  |
| — | `mod` | `annotations` | `lib.rs:57` |  |
| — | `mod` | `ase` | `lib.rs:58` |  |
| — | `mod` | `asl` | `lib.rs:59` |  |
| — | `mod` | `atn` | `lib.rs:60` |  |
| — | `mod` | `blend` | `lib.rs:61` |  |
| — | `mod` | `builder` | `lib.rs:62` |  |
| — | `mod` | `channel_resources` | `lib.rs:63` |  |
| — | `mod` | `compression` | `lib.rs:65` |  |
| — | `mod` | `csh` | `lib.rs:66` |  |
| — | `mod` | `descriptor` | `lib.rs:67` |  |
| — | `mod` | `displace_map` | `lib.rs:68` |  |
| — | `mod` | `duotone` | `lib.rs:69` |  |
| — | `mod` | `engine_data` | `lib.rs:70` |  |
| — | `mod` | `error` | `lib.rs:71` |  |
| — | `mod` | `file` | `lib.rs:72` |  |
| — | `mod` | `filter_effects` | `lib.rs:73` |  |
| — | `mod` | `fixtures` | `lib.rs:75` |  |
| — | `mod` | `flat` | `lib.rs:76` |  |
| — | `mod` | `float` | `lib.rs:77` |  |
| — | `mod` | `grd` | `lib.rs:78` |  |
| — | `mod` | `guides` | `lib.rs:79` |  |
| — | `mod` | `hdr` | `lib.rs:80` |  |
| — | `mod` | `head` | `lib.rs:81` |  |
| — | `mod` | `header` | `lib.rs:82` |  |
| — | `mod` | `image_data` | `lib.rs:83` |  |
| — | `mod` | `layer` | `lib.rs:85` |  |
| — | `mod` | `merged` | `lib.rs:87` |  |
| — | `mod` | `metadata` | `lib.rs:88` |  |
| — | `mod` | `path` | `lib.rs:89` |  |
| — | `mod` | `patterns` | `lib.rs:90` |  |
| — | `mod` | `pixels` | `lib.rs:91` |  |
| — | `mod` | `preview` | `lib.rs:92` |  |
| — | `mod` | `resources` | `lib.rs:93` |  |
| — | `mod` | `rows` | `lib.rs:94` |  |
| — | `mod` | `shc` | `lib.rs:95` |  |
| — | `mod` | `slices` | `lib.rs:96` |  |
| — | `mod` | `smart` | `lib.rs:97` |  |
| — | `mod` | `source` | `lib.rs:98` |  |
| — | `mod` | `tagged` | `lib.rs:99` |  |
| — | `mod` | `tbr` | `lib.rs:100` |  |
| — | `mod` | `testgen` | `lib.rs:104` |  |
| — | `mod` | `text` | `lib.rs:105` |  |
| — | `mod` | `tiff` | `lib.rs:106` |  |
| — | `mod` | `tree` | `lib.rs:107` |  |
| — | `mod` | `unicode_names` | `lib.rs:108` |  |
| ✓ | `pub-use` | `BlendMode` | `lib.rs:110` |  |
| — | `pub-use` | `BlendingRanges` | `lib.rs:120` |  |
| — | `pub-use` | `BlockData` | `lib.rs:128` |  |
| — | `pub-use` | `ChannelData` | `lib.rs:120` |  |
| — | `pub-use` | `ColorMode` | `lib.rs:118` |  |
| — | `pub-use` | `Compression` | `lib.rs:112` |  |
| — | `pub-use` | `Descriptor` | `lib.rs:113` |  |
| — | `pub-use` | `FileSource` | `lib.rs:126` |  |
| — | `pub-use` | `FloatImage` | `lib.rs:116` |  |
| — | `pub-use` | `GlobalLayerMask` | `lib.rs:115` |  |
| — | `pub-use` | `GrayImage` | `lib.rs:121` |  |
| — | `pub-use` | `GroupSpec` | `lib.rs:111` |  |
| — | `pub-use` | `Head` | `lib.rs:117` |  |
| — | `pub-use` | `HeadView` | `lib.rs:117` |  |
| — | `pub-use` | `Header` | `lib.rs:118` |  |
| — | `pub-use` | `ImageData` | `lib.rs:119` |  |
| — | `pub-use` | `ImageResource` | `lib.rs:123` |  |
| — | `pub-use` | `ImageResourceView` | `lib.rs:123` |  |
| — | `pub-use` | `Layer` | `lib.rs:121` |  |
| — | `pub-use` | `LayerFlags` | `lib.rs:120` |  |
| — | `pub-use` | `LayerInfo` | `lib.rs:120` |  |
| — | `pub-use` | `LayerInfoPlacement` | `lib.rs:115` |  |
| — | `pub-use` | `LayerMask` | `lib.rs:120` |  |
| ✓ | `pub-use` | `LayerNode` | `lib.rs:129` |  |
| ✓ | `pub-use` | `LayerRecord` | `lib.rs:120` |  |
| — | `pub-use` | `LayerSpec` | `lib.rs:111` |  |
| — | `pub-use` | `MaskData` | `lib.rs:120` |  |
| — | `pub-use` | `MaskParameters` | `lib.rs:120` |  |
| — | `pub-use` | `MaskSpec` | `lib.rs:111` |  |
| — | `pub-use` | `PixelData` | `lib.rs:111` |  |
| — | `pub-use` | `PlaneLayout` | `lib.rs:112` |  |
| — | `pub-use` | `Preview` | `lib.rs:122` |  |
| — | `pub-use` | `PsdBuilder` | `lib.rs:111` |  |
| — | `pub-use` | `PsdError` | `lib.rs:114` |  |
| ✓ | `pub-use` | `PsdFile` | `lib.rs:115` |  |
| — | `pub-use` | `ReadAt` | `lib.rs:127` |  |
| — | `pub-use` | `RealMask` | `lib.rs:120` |  |
| ✓ | `pub-use` | `Rect` | `lib.rs:120` |  |
| — | `pub-use` | `ResolutionInfo` | `lib.rs:123` |  |
| — | `pub-use` | `ResourceData` | `lib.rs:123` |  |
| — | `pub-use` | `ResourceIter` | `lib.rs:123` |  |
| — | `pub-use` | `Result` | `lib.rs:114` |  |
| — | `pub-use` | `RgbaImage` | `lib.rs:121` |  |
| — | `pub-use` | `RowDecoder` | `lib.rs:124` |  |
| — | `pub-use` | `SectionDivider` | `lib.rs:128` |  |
| — | `pub-use` | `SectionType` | `lib.rs:128` |  |
| — | `pub-use` | `Source` | `lib.rs:127` |  |
| — | `pub-use` | `Stored` | `lib.rs:127` |  |
| — | `pub-use` | `TaggedBlock` | `lib.rs:128` |  |
| — | `pub-use` | `Version` | `lib.rs:118` |  |
| — | `pub-use` | `VersionedDescriptor` | `lib.rs:113` |  |

### `atn` (28 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_ACTIONS` | `atn.rs:52` | Most actions read from one set (Photoshop's own sets hold a few dozen). |
| — | `const` | `MAX_ITEMS` | `atn.rs:54` | Most steps read from one action. |
| — | `const` | `MAX_SETS` | `atn/sets.rs:12` | Whole-archive resource ceilings, not Photoshop format maxima. Per-set/action ceilings still apply. |
| — | `const` | `MAX_TOTAL_ACTIONS` | `atn/sets.rs:14` | Maximum action headers across the complete archive, including any metadata sidecar. |
| — | `const` | `MAX_TOTAL_ITEMS` | `atn/sets.rs:16` | Maximum steps across the complete archive, including any metadata sidecar. |
| — | `const` | `VERSION` | `atn.rs:50` | The version written by this module (Photoshop 6 and every later release). |
| — | `enum` | `AtnEvent` | `atn.rs:247` | A Photoshop event id: a four-character code (`GsnB`) or a string name (`trim`). |
| — | `fn` | `parse` | `atn.rs:370` | Parses a version 12 or 16 `.atn` file, working out the encoding of its 8-bit names (see the module docs). |
| — | `fn` | `parse_sets` | `atn/sets.rs:52` | Read every set in a version-16 file, in order, with one version prefix and strict EOF. A malformed later set fails the whole result. Version12 retains the existing one-set/tail contract. |
| — | `fn` | `parse_sets_with_encoding` | `atn/sets.rs:58` | [`parse_sets`] with one legacy name encoding for the complete file. Automatic detection also uses the complete stream; its diagnostic is attached once to the first set. |
| — | `fn` | `parse_sets_with_spans` | `atn/sets.rs:66` | Read a strict complete version16 archive, retaining physical record/field ranges. Legacy version12 conversion is deliberately excluded: its descriptor dialect cannot be spliced unchanged into a version16 library. Existing import APIs still accept it. A header without any real set remains invalid; an empty logical library needs a valid carrier. |
| — | `fn` | `parse_with_encoding` | `atn.rs:377` | [`parse`], reading 8-bit names in `encoding` (a label such as `shift_jis`, `gbk`, `big5`, `euc-kr`, `windows-1252`, `macintosh`) instead of working it out. An unknown label, or one for an encoding that cannot hold an 8-bit name (UTF-16, `replacement`), is an error. |
| — | `fn` | `write` | `atn.rs:547` | Writes an `.atn` file (version 16). |
| — | `fn` | `write_sets` | `atn/sets.rs:115` | Write all sets under one version16 prefix. Validate aggregate counts before allocating output. At least one set is required; an empty set is valid. Stored names/descriptors stay verbatim. |
| — | `pub-use` | `MAX_SETS` | `atn.rs:47` |  |
| — | `pub-use` | `MAX_TOTAL_ACTIONS` | `atn.rs:47` |  |
| — | `pub-use` | `MAX_TOTAL_ITEMS` | `atn.rs:47` |  |
| — | `pub-use` | `parse_sets` | `atn.rs:47` |  |
| — | `pub-use` | `parse_sets_with_encoding` | `atn.rs:47` |  |
| — | `pub-use` | `parse_sets_with_spans` | `atn.rs:47` |  |
| — | `pub-use` | `write_sets` | `atn.rs:47` |  |
| — | `struct` | `AtnAction` | `atn.rs:169` | One action of a set. |
| — | `struct` | `AtnActionSpan` | `atn.rs:86` | One physical action. Header ranges let a library edit one field without normalizing others. |
| — | `struct` | `AtnFile` | `atn.rs:123` | A parsed action set. |
| — | `struct` | `AtnItem` | `atn.rs:189` | One step of an action: a Photoshop event with its parameters. |
| — | `struct` | `AtnItemSpan` | `atn.rs:111` | One original event, even when it maps to several native command steps. |
| — | `struct` | `AtnSetSpan` | `atn.rs:69` | One physical set, including its original header fields and action occurrences. |
| — | `struct` | `SpannedAtnArchive` | `atn.rs:60` | A complete version16 archive and byte provenance into its original input. Ranges address the caller's input, including original names/flags/descriptor encodings. No source bytes are copied or rewritten by this parser. |

### `tiff` (26 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `FILTER_MASK_DEFAULT` | `tiff/layered.rs:35` | The filter-mask block (`FMsk`) Photoshop writes in a layered TIFF: the same red 50% overlay as [`GlobalLayerMask::photoshop_default`], without the kind byte. |
| — | `const` | `SIGNATURE` | `tiff.rs:56` | Header string of 37724 data with PSD-sized (4-byte) lengths. |
| — | `const` | `SIGNATURE_PSB` | `tiff.rs:58` | Header string of 37724 data with PSB-sized (8-byte) lengths for the long keys. |
| — | `const` | `TAG_IMAGE_RESOURCES` | `tiff/layered.rs:31` | The TIFF tag holding the image resources (type UNDEFINED or BYTE). |
| — | `const` | `TAG_IMAGE_SOURCE_DATA` | `tiff/layered.rs:29` | The TIFF tag holding [`ImageSourceData`] (`ImageSourceData`, type UNDEFINED). |
| — | `enum` | `ByteOrder` | `tiff.rs:41` | The byte order of a TIFF container (and so of the Photoshop data inside it). |
| — | `fn` | `alpha_identifiers` | `tiff/layered.rs:268` | Resource 1053 as Photoshop numbers it: 0 for the transparency (when `transparency`), then 3, 4, 5, ... for `count` extra channels. |
| — | `fn` | `ifd_channel_resources` | `tiff/layered.rs:216` | Adjusts the PSD model's channel resources to the samples the IFD stores ([`IfdChannels`]), as Photoshop pairs them: the alpha identifiers (1053), the Quick Mask channel id (1022), the names (1006, 1045) and DisplayInfo (1077). A resource too short for what it should hold is left as it is. |
| — | `fn` | `interleaved_to_planar` | `tiff/layered.rs:333` | The samples of an interleaved image in native byte order as the planes of a PSD merged image: planar, big-endian, the first `invert` channels inverted (PSD stores CMYK ink as `max - value`). `bps` is 1 (u8), 2 (u16) or 4 (f32). An error when `data` does not hold `pixels × channels` samples. |
| — | `fn` | `layer_info_key` | `tiff.rs:61` | The layer-info block key Photoshop uses for a bit depth. |
| — | `fn` | `photoshop_layer_blocks` | `tiff/layered.rs:127` | Adds the blocks Photoshop writes on every layer of a layered TIFF when the layer does not carry them already: `lnsr` (`layr`), `clbl` (on), `infx` (off), `knko` (0), `lspf` (none locked) and `lclr` (no label), after `lyid` (or `luni`), as Photoshop orders them. |
| — | `fn` | `planar_to_interleaved` | `tiff/layered.rs:354` | The first `channels` planes of a PSD merged image (planar, big-endian) as interleaved samples in native byte order, the first `invert` channels un-inverted. An error when `planes` is shorter than those planes. |
| — | `fn` | `resources_from_bytes` | `tiff.rs:298` | Parses a 34377 tag (image resources). Little-endian resource blocks (`MIB8`) are converted; resource payloads other than the typed numeric ones are kept as stored. |
| — | `fn` | `resources_to_bytes` | `tiff.rs:323` | Serializes image resources for a 34377 tag (big-endian, which every reader expects). |
| — | `fn` | `strip_foreign_order_blocks` | `tiff/layered.rs:175` | Removes the blocks kept verbatim from a little-endian TIFF because their layout is unknown ([`TaggedBlock::is_foreign_order`]) before `file` is written as a PSD: their bytes are in the wrong order for a PSD and cannot be converted. A save back to a little-endian TIFF keeps them. Returns what was removed, for the caller to report. |
| — | `fn` | `swap_plane` | `tiff/layered.rs:373` | One plane between big-endian (PSD) and native byte order, either way (the swap is its own inverse): for a TIFF extra sample that becomes a merged-image plane, or the reverse. |
| — | `fn` | `transcode_blocks` | `tiff/transcode.rs:4` | Converts the tagged blocks after the 37724 header string from `from` to `to`. |
| — | `fn` | `transcode_blocks_after` | `tiff/transcode.rs:11` | [`transcode_blocks`] written after `prefix`, in one buffer sized for both. |
| — | `fn` | `transcode_layer_info` | `tiff/transcode.rs:21` | Converts a layer-info body (the data of a `Layr` / `Lr16` / `Lr32` block) between orders. |
| — | `fn` | `transcode_resources` | `tiff/transcode.rs:28` | Converts image-resource blocks (a 34377 tag) between orders. |
| — | `mod` | `ids` | `tiff/layered.rs:38` | Image resources about the extra channels (spot and alpha channels). |
| — | `mod` | `layered` | `tiff.rs:333` | What Photoshop writes beside a layered TIFF's layer data, and how the TIFF's samples line up with the PSD model's channels. |
| — | `mod` | `transcode` | `tiff.rs:341` | Field-by-field byte-order conversion of Photoshop structures.  Every function reads one structure in the source order and writes it in the target order, so output lengths equal input lengths and every length field stays valid. Layouts follow the Adobe PSD specification; the walker only needs to know where the integers, doubles and four-character keys are, not what they mean. |
| — | `struct` | `IfdChannels` | `tiff/layered.rs:199` | How a layered TIFF's IFD stores the PSD merged image's channels: colour, then (when `write_alpha`) the transparency, then the first `kept` of the `extra` spot and alpha channels. |
| — | `struct` | `ImageSourceData` | `tiff.rs:72` | The contents of an `ImageSourceData` tag, in the big-endian PSD model. |
| — | `struct` | `StrippedBlock` | `tiff/layered.rs:161` | A block [`strip_foreign_order_blocks`] removed. |

### `descriptor` (21 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_DEPTH` | `descriptor.rs:14` | Maximum nesting depth accepted when parsing (fuzz safety). |
| — | `const` | `STRING_IDS` | `descriptor.rs:72` | Four-character class and key ids Photoshop writes as length-4 strings, never as codes (`00000004 'warp'`, not `00000000 'warp'`). |
| — | `enum` | `Id` | `descriptor.rs:78` | A class / key / type identifier: a length-prefixed string, where a stored length of 0 means a 4-character code follows. |
| — | `enum` | `IdRef` | `descriptor/borrowed.rs:10` | An identifier with its explicit wire encoding. |
| — | `enum` | `ReferenceItem` | `descriptor.rs:149` | One element of an `'obj '` reference. |
| — | `enum` | `ReferenceRef` | `descriptor/borrowed.rs:82` | A borrowed reference item. |
| — | `enum` | `UnicodeRef` | `descriptor/borrowed.rs:18` | A Unicode string without interpretation or normalization. |
| — | `enum` | `Value` | `descriptor.rs:201` | A descriptor value, tagged by its OSType. |
| — | `enum` | `ValueRef` | `descriptor/borrowed.rs:50` | A borrowed value. No variant owns a child model or payload. |
| — | `fn` | `append_descriptor` | `descriptor/borrowed.rs:269` | Append without cloning the model or staging serialized output.  Traversal uses constant call-stack depth and O(nesting depth) heap frames. Views must terminate, remain stable and contain no cycles. Existing bytes in out are untouched; only count placeholders in newly appended data are patched. |
| — | `mod` | `borrowed` | `descriptor.rs:10` |  |
| — | `struct` | `Class` | `descriptor.rs:129` | A class reference: display name + class id. |
| — | `struct` | `ClassRef` | `descriptor/borrowed.rs:26` | A borrowed class. |
| — | `struct` | `Descriptor` | `descriptor.rs:282` | An ActionDescriptor: class plus ordered key/value items. |
| — | `struct` | `ObjectArray` | `descriptor.rs:272` | `ObAr` object array. Undocumented in the Adobe spec; the layout follows ag-psd (MIT): a u32 (observed as the element count / version 16) followed by a descriptor-shaped body whose values are usually `UnFl`. |
| — | `struct` | `ParseLimits` | `descriptor.rs:23` | Per-container limits for parsing descriptor trees.  Limits apply to every nested descriptor and `VlLs` list, before allocation. They are not a total memory budget; byte strings and other value types retain their existing input-length checks. Defaults preserve the unrestricted counts accepted by the original API. Nesting remains bounded by [`MAX_DEPTH`]. |
| — | `struct` | `UnicodeString` | `descriptor.rs:40` | A Photoshop Unicode string: UTF-16 code units, preserved exactly (including any trailing NUL and unpaired surrogates). |
| — | `struct` | `VersionedDescriptor` | `descriptor.rs:370` | A descriptor prefixed by a u32 version (16 in all current Photoshop files). |
| — | `trait` | `DescriptorView` | `descriptor/borrowed.rs:33` | A finite, stable, acyclic descriptor view. |
| — | `trait` | `ReferencesView` | `descriptor/borrowed.rs:45` | A finite, stable reference sequence. |
| — | `trait` | `ValuesView` | `descriptor/borrowed.rs:40` | A finite, stable, acyclic value sequence. |

### `smart` (21 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_BAKE_PIXELS` | `smart.rs:34` | The most pixels a baked smart object may have: 2^24 (256 MiB as float RGBA). The size comes from the file's transform, which is untrusted. |
| — | `fn` | `contains_linked_record` | `smart.rs:836` | Whether the complete record `record` (length field and padding included) is in a linked layer block's data, without decoding any file bytes. |
| — | `fn` | `copy_linked_record` | `smart.rs:850` | The record with id `uuid` copied under `new_uuid` (at most 255 bytes), with its length field and padding; the rest of the record (embedded, external or alias data) is kept. |
| — | `fn` | `embedded_file_header` | `smart.rs:617` | Read an embedded item's header from a possibly partial/deferred item buffer. This deliberately does not require its declared payload to be present. A malformed header or a non-embedded item is an error, not an empty embedded file. Callers walking framed records may continue to the next record after such an error. Ported from PhotoCraft's linked-item reader; record versions remain forward-compatible. |
| — | `fn` | `encode_embedded_file` | `smart.rs:655` | One embedded-file record (`liFD`, version 7: no open descriptor, no child document, no modification time, unlocked) with its length field and padding to 4, ready to append to a linked layer block's data. The type is [`file_type`] of the bytes; the id is cut to 255 bytes. |
| — | `fn` | `file_type` | `smart.rs:640` | The four-character file type Photoshop records for an embedded file, from its first bytes: `8BPS` (`8BPB` for a PSB), `PNGf`, `JPEG`, `TIFF`, `GIFf`, or four spaces. |
| — | `fn` | `is_linked_layer_key` | `smart.rs:523` | `true` for the keys of the linked layer blocks. |
| — | `fn` | `iter_linked_records` | `smart.rs:741` | Stream the same raw views as [`linked_records`] without allocating a record list. Complete frames with malformed inner headers do not hide subsequent frames; an incomplete tail is yielded once with no identifier. |
| — | `fn` | `linked_files` | `smart.rs:530` | The records of a linked layer block's data (spec: "Linked Layer"): length, kind, version, unique id, original file name, type, creator, data length, optional descriptors, then the data. A damaged record ends the list; the records before it are returned. |
| — | `fn` | `linked_records` | `smart.rs:734` | The records of a linked layer block's data, in order, each with its unique id when its header is readable. A tail that is no complete record is returned as one record without an id. |
| — | `fn` | `linked_uuids` | `smart.rs:758` | The unique ids of every record of a linked layer block's data that has a readable one. |
| — | `fn` | `rebuild_linked_block` | `smart.rs:765` | A linked layer block's data with the records `keep` accepts (by unique id, lossy UTF-8) and every record without a readable id, then the records of `add` (see [`encode_embedded_file`]) appended. `None` when nothing would change. |
| — | `fn` | `select_linked_records` | `smart.rs:787` | Only the complete records `keep(uuid, raw record)` accepts, for copying smart objects to another document: unlike [`rebuild_linked_block`], records without an id and a damaged tail are left out, so a copy never carries unrelated embedded files. An id must be valid UTF-8 to be selected: one that is not, but whose lossy text `keep` accepts, is an error, as is a selected record that is cut short. `Ok(None)` when every record is selected and complete (the data can be shared as it is). |
| — | `fn` | `square_to_quad` | `smart.rs:333` | The projective map taking the unit square's corners (0,0), (1,0), (1,1), (0,1) to `q` (Heckbert's square-to-quad), as a 3×3 matrix applied to (u, v, 1). |
| — | `pub-use` | `PlacedLayerOptions` | `smart.rs:30` |  |
| — | `struct` | `EmbeddedFileHeader` | `smart.rs:594` | Header of an embedded (`liFD`) linked-layer item, without reading its payload. Offsets are relative to the item (not its enclosing eight-byte length field). A deferred reader can supply just the header, then validate the payload range against the full record length before reading those bytes. |
| — | `struct` | `LinkedFile` | `smart.rs:509` | A file embedded in (or linked from) the document: one record of a linked layer block (`lnk2`, `lnkD`, `lnk3`, `lnkE`). |
| — | `struct` | `LinkedRecord` | `smart.rs:680` | One record of a linked layer block's data, unparsed. |
| — | `struct` | `PlacedLayerOptions` | `smart/write.rs:12` | What a `SoLd` block holds besides the placement. |
| — | `struct` | `SmartObject` | `smart.rs:355` | A placed layer (smart object): `SoLd` / `SoLE` (placed layer data) or the older `PlLd`. |
| — | `struct` | `Warp` | `smart.rs:38` | A placed layer's warp. |

### `compression` (15 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_DECODED_BYTES` | `compression.rs:58` | Maximum number of decoded bytes a single decode call may produce: 8 GiB on 64-bit targets, 2 GiB elsewhere.  The decoders bound their output by their input on their own (RLE expands at most 64x, Raw needs every byte present), so this is a backstop against decompression bombs, not the main guard. It has to fit real PSBs: a 30000² RGB merged image is 2.7 GB, and a 33000² 16-bit layer channel is 2.2 GB, both of which a 2 GiB cap turned into empty layers (photocraft#375). |
| — | `enum` | `Compression` | `compression.rs:63` | Compression method stored before channel / image data. |
| — | `enum` | `PlaneStream` | `compression.rs:795` | Staged access to a sequence of encoded image planes (e.g. a single layer channel or a multi-plane merged image).  Unlike [`decode_planes`], this lets callers: - borrow uncompressed (`Raw`) planes directly from the input slice without copying, - read only a prefix of `total_planes` (for example skipping trailing spot channels), - supply their own per-plane allocation, memory budget, and RLE/ZIP recovery policy. |
| — | `fn` | `decode_planes` | `compression.rs:372` | Decodes planar data (excluding the 2-byte compression field). |
| — | `fn` | `encode_planes` | `compression.rs:413` | Encodes planar data (excluding the 2-byte compression field). |
| — | `fn` | `predict` | `compression.rs:901` | Applies horizontal delta prediction in place (encoder side).  * 1/8-bit: byte-wise delta per row. * 16-bit: big-endian u16 sample delta per row. * 32-bit: each row's samples are split into four byte planes (MSB plane first) and the resulting row is byte-wise delta coded, as Photoshop does. |
| — | `fn` | `read_rle_row_counts` | `compression.rs:519` | Reads `rows` RLE byte-count entries (`u16` for PSD, `u32` for PSB) from `data`, returning the parsed counts and the remaining row-payload slice. |
| — | `fn` | `unpredict` | `compression.rs:968` | Reverses [`predict`] in place (decoder side). |
| — | `fn` | `unpredict_with_scratch` | `compression.rs:984` | Reverses prediction without allocating, using caller-accounted scratch memory.  `buf` must contain exactly `planes * height` complete rows. For 32-bit samples, `scratch` must hold at least one row (`width * 4` bytes); other depths need none. Layout, input length and scratch capacity are checked before any bytes are changed. Scratch contents are overwritten. Unlike [`unpredict`], partial or surplus rows are rejected, making this suitable for callers with explicit decode budgets. |
| — | `fn` | `zip_compress` | `compression.rs:631` | zlib-compresses `data` at the default level. |
| — | `fn` | `zip_decompress` | `compression.rs:729` | Decompresses a zlib stream, requiring at least `expected` output bytes and returning exactly `expected`.  The output is reserved fallibly and read in chunks, never past `expected` bytes, so a stream declaring a huge size reports an error on a machine without that much memory instead of aborting. |
| — | `fn` | `zip_decompress_up_to` | `compression.rs:761` | Decompresses a zlib stream up to `limit` output bytes, verifying the zlib trailer when the stream ends within `limit`.  Unlike [`zip_decompress`], a stream that ends cleanly with fewer than `limit` bytes returns the bytes produced so far so callers can apply their own recovery (such as zero-padding a short layer channel). Corrupt streams, bad Adler-32 checksums, or streams that produce more than `limit` bytes return an error. |
| — | `mod` | `packbits` | `compression.rs:103` | PackBits (Apple / TIFF) run-length coding as used by Photoshop RLE. |
| — | `struct` | `PlaneLayout` | `compression.rs:328` | Geometry of a set of planes to encode/decode. |
| — | `struct` | `ZlibEncoder` | `compression.rs:18` | An incremental zlib encoder for PSD/PSB channel streams.  PhotoCraft can encode very large channels a band at a time without keeping the compressed stream's full input or output beside the pixels. `take_output` drains bytes produced so far; call [`finish`](Self::finish) once all channel data has been written. |

### `layer` (15 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `CHANNEL_REAL_USER_MASK` | `layer.rs:19` | Channel id of the real user-supplied layer mask (when both a user mask and a vector mask are present). |
| — | `const` | `CHANNEL_TRANSPARENCY` | `layer.rs:14` | Channel id of the transparency mask. |
| — | `const` | `CHANNEL_USER_MASK` | `layer.rs:16` | Channel id of the user-supplied layer mask. |
| — | `const` | `MAX_LAYER_CHANNELS` | `layer.rs:22` | Maximum number of channels per layer accepted by the parser. |
| — | `enum` | `MaskData` | `layer.rs:335` | The layer mask data field of a layer record. |
| — | `struct` | `BlendRange` | `layer.rs:357` | One blending range entry. |
| — | `struct` | `BlendingRanges` | `layer.rs:350` | Layer blending ranges ("Blend If"), stored raw. The data is a sequence of 8-byte entries: composite gray first, then one per channel; each entry is source (black lo, black hi, white lo, white hi) then destination. |
| — | `struct` | `ChannelData` | `layer.rs:387` | Encoded image data for one layer channel.  The encoded bytes are in `data`, or, for a file parsed by [`PsdFile::from_source`](crate::PsdFile::from_source), still in the source at `stored` (and `data` is empty). Every method here reads them from wherever they are; two channels are equal when their bytes are, wherever each one keeps them. |
| — | `struct` | `LayerFlags` | `layer.rs:85` | Layer record flag byte. |
| — | `struct` | `LayerInfo` | `layer.rs:730` | Layer info: layer records plus their channel image data. |
| — | `struct` | `LayerMask` | `layer.rs:172` | Layer mask / adjustment layer data. |
| ✓ | `struct` | `LayerRecord` | `layer.rs:481` | A layer record together with its channel image data. |
| — | `struct` | `MaskParameters` | `layer.rs:143` | Optional mask parameters (present when mask flag bit 4 is set). |
| — | `struct` | `RealMask` | `layer.rs:160` | "Real" user mask fields (present in 36+-byte mask records). |
| ✓ | `struct` | `Rect` | `layer.rs:27` | A rectangle as stored in PSD files (top, left, bottom, right). |

### `ase` (14 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_GROUPS` | `ase.rs:36` | Most groups read from one file. |
| — | `const` | `MAX_NAME_UNITS` | `ase.rs:38` | Longest name read or written, in UTF-16 code units. |
| — | `const` | `MAX_SWATCHES` | `ase.rs:34` | Most colour entries read from one file. |
| — | `const` | `SIGNATURE` | `ase.rs:32` | File signature. |
| — | `const` | `UNNAMED_GROUP` | `ase.rs:219` | The name of a group that has none. |
| — | `enum` | `AseColor` | `ase.rs:49` | A colour as stored. |
| — | `enum` | `AseEntry` | `ase.rs:110` | A top-level entry: a colour, or a group of colours (the format has one level of groups). |
| — | `enum` | `AseKind` | `ase.rs:70` | The colour type of an entry. |
| — | `fn` | `parse` | `ase.rs:298` | Parse an `.ase` file. A wrong signature or version, a truncated block, a block count beyond the data, more than [`MAX_SWATCHES`] colors or more than [`MAX_GROUPS`] groups is an error; never panics. Unknown block types are skipped, a group end without a start is ignored, and a group left open at the end (or a group started inside another) is closed. |
| — | `fn` | `sniff` | `ase.rs:173` | `true` when `head` (the first bytes of a file) starts like a swatch exchange file. Aseprite sprites use the same `.ase` extension and start with a size and the magic `E0 A5` instead. |
| — | `fn` | `write` | `ase.rs:409` | Write an `.ase` file (version 1.0). Fails only when a block or the block count overflows the format's 32-bit fields or there are more than [`MAX_SWATCHES`] colors or more than [`MAX_GROUPS`] groups. |
| — | `struct` | `AseFile` | `ase.rs:124` | A parsed `.ase` file. |
| — | `struct` | `AseSwatch` | `ase.rs:99` | One colour entry. |
| — | `struct` | `UniqueNames` | `ase.rs:182` | The swatch and group names a reader has handed out. Swatches and groups share one set of names, as in a document; a name already taken gets the first free number ("Black 2"). [`Self::reserve`] marks names that exist before the file is read (an application's own library), so the file's names are numbered against them. |

### `patterns` (13 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_PAT_PATTERNS` | `patterns.rs:610` | The most patterns a `.pat` file may hold: more are refused on read and on write. |
| — | `fn` | `block_has_user_mask` | `patterns.rs:548` | Whether `Patt` / `Pat2` / `Pat3` block data keeps a pattern's transparency in the user mask array, as PhotoCraft wrote it before photocraft#8054. Photoshop refuses such a file, so a save must rewrite the block rather than keep it. Unreadable data counts as `false`. |
| — | `fn` | `block_key` | `patterns.rs:601` | Tagged-block key for patterns of a document at `depth` bits. |
| — | `fn` | `mode_channels` | `patterns.rs:99` | Colour channels implied by a PSD colour mode. |
| — | `fn` | `parse_pat_file` | `patterns.rs:613` | Parses a `.pat` pattern file. |
| — | `fn` | `parse_pattern_block` | `patterns.rs:501` | Parses the data of a `Patt` / `Pat2` / `Pat3` global block. |
| — | `fn` | `parse_pattern_block_with` | `patterns.rs:507` | [`parse_pattern_block`] charging `budget`, so several blocks of one document share one limit. Charges are monotonic even when a later record in the block fails. |
| — | `fn` | `pattern_block_memory` | `patterns.rs:526` | Inspect a pattern block's dimensions and decoded sizes without allocating pixel planes. Uses the pixel parser’s structural validation and shared decode limits. Returns earlier records even if a later record is malformed, since those can decode first. |
| — | `fn` | `write_pat_file` | `patterns.rs:633` | Writes a `.pat` pattern file. |
| — | `fn` | `write_pattern_block` | `patterns.rs:588` | Serializes patterns as `Patt` / `Pat2` / `Pat3` block data. |
| — | `struct` | `PatternBudget` | `patterns.rs:44` | Decoded bytes left for the patterns of one parse. Shared by every pattern read in one call, so many patterns can't each claim the whole per-pattern allowance. |
| — | `struct` | `PatternMemory` | `patterns.rs:199` | Pixel storage needed by a pattern, inspected without decoding channel data. |
| — | `struct` | `PsdPattern` | `patterns.rs:77` | One pattern tile with planar, big-endian samples. |

### `resources` (13 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `enum` | `ResourceData` | `resources.rs:375` | Typed view of a known resource. |
| — | `fn` | `decode_resource_name` | `resources.rs:55` | Decodes an image-resource header's MacRoman name bytes, without the length or padding. Bytes that also look like UTF-8 or a BOM are still interpreted as MacRoman. |
| — | `fn` | `encode_legacy_name` | `resources.rs:49` | Encode a name for a legacy Pascal field: printable ASCII up to 255 bytes, with other characters replaced by `?`. |
| — | `fn` | `encode_resource_name` | `resources.rs:62` | Encodes an image-resource header name as at most 255 MacRoman bytes, without the length or padding. If any character cannot be encoded as MacRoman, uses the printable-ASCII and `?` fallback of [`encode_legacy_name`] for the whole name. |
| — | `fn` | `unique_exif_xmp` | `resources.rs:419` | Read the unique EXIF and XMP image resources, rejecting duplicates and invalid XMP UTF-8. EXIF bytes retain any optional container prefix; trailing XMP NULs are removed. |
| — | `fn` | `version_info_resource` | `resources.rs:520` | Builds the data for a 1057 version info resource, with the writer and reader names Photoshop 2026 writes ("Adobe Photoshop", "Adobe Photoshop 2026"), without a NUL terminator. |
| — | `mod` | `ids` | `resources.rs:10` | Well-known resource ids. |
| — | `struct` | `ImageResource` | `resources.rs:83` | One image resource block. |
| — | `struct` | `ImageResourceView` | `resources.rs:99` | An image-resource record that borrows its name and data from the PSD/PSB input.  Use [`ImageResourceView::into_owned`] only when the data must outlive the input bytes. Parsing a view does not allocate proportional to the resource's declared size. |
| — | `struct` | `ResolutionInfo` | `resources.rs:221` | Fixed-point resolution info (resource 1005).  `h_res_fixed` and `v_res_fixed` are always pixels per inch (16.16 fixed). `h_res_unit` and `v_res_unit` only say how to display that number (1 = pixels/inch, 2 = pixels/cm) and do not rescale the stored value. |
| — | `struct` | `ResourceIter` | `resources.rs:144` | Lazily parses image-resource records from a borrowed resource section.  Records are yielded one at a time. If a record is malformed, the iterator yields its error once and then stops; records yielded before it remain usable. |
| — | `struct` | `Thumbnail` | `resources.rs:320` | The thumbnail resource (1036; 1033 in Photoshop 4, whose samples are BGR): a 28-byte big-endian header and the image data (Adobe's specification, "Thumbnail resource format"). Photoshop writes format 1 (JFIF), 24 bits per pixel, one plane, with the long side at 160 pixels or less. |
| — | `struct` | `VersionInfo` | `resources.rs:278` | Version info (resource 1057). |

### `abr` (12 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_BRUSHES` | `abr.rs:45` | Most brushes read from one file. |
| — | `const` | `MAX_EDGE` | `abr.rs:43` | Largest sampled tip edge accepted (Photoshop's own limit is 5000 px). |
| — | `const` | `MAX_FOLDER_DEPTH` | `abr.rs:335` | Deepest folder nesting read from or written to a preset hierarchy; deeper folders are merged into their ancestor at this depth. |
| — | `const` | `MAX_TOTAL_BYTES` | `abr.rs:50` | Cap on decoded sample bytes over the whole file (2 GiB on 64-bit targets, matching Photoshop's 2 GB `.abr` limit). 32-bit targets (wasm) keep 512 MiB: the file, its base64 copies and the decoded tips must all fit a 4 GiB address space, and running out there aborts instead of returning an error. |
| — | `enum` | `LegacyTip` | `abr.rs:81` | A legacy (v1/v2) tip. |
| — | `fn` | `parse` | `abr.rs:495` | Parses an `.abr` file. |
| — | `fn` | `write_v12` | `abr.rs:535` | Writes a v1 or v2 file. Sampled tips are PackBits-compressed when `rle`. |
| — | `fn` | `write_v6` | `abr.rs:588` | Writes a v6 (`subversion` 1 or 2) file: sampled tips, embedded patterns and the preset descriptors (each a `brushPreset` object), listed under `Brsh`. Every preset is at the top level ([`write_v6_folders`] keeps folders). |
| — | `fn` | `write_v6_folders` | `abr.rs:637` | [`write_v6`] that also writes the preset hierarchy (`phry`): `folders` holds each preset's folder path (outermost first; empty = top level), parallel to `presets`. With no folders (an empty slice, or only empty paths) no hierarchy is written. |
| — | `struct` | `AbrFile` | `abr.rs:112` | A parsed brush file. |
| — | `struct` | `AbrSample` | `abr.rs:55` | A sampled tip: one grayscale plane where the maximum value is full paint. |
| — | `struct` | `LegacyBrush` | `abr.rs:99` | A legacy (v1/v2) brush. |

### `fixtures` (11 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `LAYERED_20MP` | `fixtures.rs:301` | A 20 MP (5472 × 3648) layered photo: background, 5 layers in 2 groups (one closed), a mask and a drop shadow. |
| — | `const` | `LAYOUT_150` | `fixtures.rs:305` | A 150-layer A4 layout at 300 ppi (2480 × 3508): background + 149 layers in 15 groups, with masks, hidden layers, closed groups and drop shadows. |
| — | `const` | `PSB_4GB` | `fixtures.rs:86` | The layered 4.38 GB PSB (25,000² px, raw): layer data and the merged image past 4 GiB. |
| — | `const` | `PSB_CASES` | `fixtures.rs:72` | The 4–5 GB PSB generated for photocraft#375 and photocraft#216. |
| — | `const` | `PSD_2GB` | `fixtures.rs:68` | A 2.02 GB layered PSD just under Photoshop's 2 GB cap: 17,000² px, one raw full-canvas layer (289 MB per channel) and the raw merged image. |
| — | `const` | `PSD_MAX_FILE_BYTES` | `fixtures.rs:29` | Photoshop's PSD size cap: files of 2 GB or more must be PSB. |
| — | `const` | `PSD_MAX_SIDE` | `fixtures.rs:31` | Photoshop's PSD side cap (px). |
| — | `fn` | `sample` | `fixtures.rs:35` | The 8-bit sample of channel `c` (0..3 colour, 3 = alpha) at (`x`, `y`) in a [`Streamed`] file. RLE files ignore `x` (constant rows compress to almost nothing). 16-bit files store `v * 257`. |
| — | `struct` | `Grid` | `fixtures.rs:288` | A layered document: a background and a grid of layers, one group per grid row. |
| — | `struct` | `GridLayer` | `fixtures.rs:309` | What a grid layer carries. |
| — | `struct` | `Streamed` | `fixtures.rs:45` | A large RGB file written row by row. |

### `path` (11 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `RECORD_LEN` | `path.rs:19` | Length of one path record in bytes (selector + data). |
| — | `fn` | `clipping_path_name` | `path.rs:258` | Extract the raw Pascal-string path name bytes from a Clipping Path Name resource (2999).  Returns `None` if the resource is empty or truncated before the declared name length. |
| — | `fn` | `clipping_path_resource` | `path.rs:265` | Encode a Clipping Path Name resource (2999): legacy Pascal name followed by 16.16 unsigned fixed-point flatness. |
| — | `fn` | `f64_to_fixed` | `path.rs:109` | Fraction → fixed 8.24 (rounded, saturating). |
| — | `fn` | `fixed_to_f64` | `path.rs:104` | Fixed 8.24 → fraction. |
| — | `mod` | `selector` | `path.rs:22` | Record selectors (spec table "Path data record types"). |
| — | `struct` | `PathData` | `path.rs:115` | A parsed path record list. |
| — | `struct` | `PathRecord` | `path.rs:45` | One 26-byte path record, kept raw. |
| — | `struct` | `PsdKnot` | `path.rs:80` | A Bézier knot as fractions of the document size: `(x, y)` pairs. |
| — | `struct` | `PsdSubpath` | `path.rs:93` | A subpath: its knots, closed flag and path operation. |
| — | `struct` | `VectorMaskBlock` | `path.rs:218` | A vector mask block (`vmsk` / `vsms`): version, flags and path records. |

### `tagged` (11 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `PSB_LONG_KEYS` | `tagged.rs:20` | Keys whose length field is 8 bytes in PSB files: the thirteen the Adobe specification lists, plus keys Photoshop also writes with 8-byte lengths although the specification omits them (observed in real PSB files, e.g. `lnkE` and `cinf` in the ag-psd test set, and expected by other PSB readers such as psd-tools). Reading one of these with a 4-byte length misaligns every block after it (photocraft#200). |
| — | `enum` | `BlockData` | `tagged.rs:138` | Typed view of a known block. |
| — | `enum` | `SectionType` | `tagged.rs:82` | Layer section divider type (`lsct`). |
| — | `fn` | `append_layer_effects_data` | `tagged.rs:695` | Append the data of an lfx2 block: fixed version words 0 and 16, then a descriptor.  No outer signature, key, length or padding is written. Existing output is preserved. Descriptor semantics are the caller's responsibility; no values are normalized. Views inherit the borrowed writer's finite, stable, acyclic contract and O(depth) heap traversal. No owned model conversion or serialized temporary is created. |
| — | `fn` | `append_smart_object_data` | `tagged.rs:714` | Append SoLd data: the soLD signature, version 4 and descriptor version 16.  No outer block key, length or padding is written. The descriptor is supplied unchanged by the caller. This inherits the append semantics and finite, stable, acyclic borrowed-view contract of [append_layer_effects_data]. |
| — | `fn` | `append_solid_color_data` | `tagged.rs:704` | Append the data of a SoCo block: fixed descriptor version 16, then a descriptor.  This is data-only, with the same append and borrowed-view contract as [append_layer_effects_data]. The caller supplies the color descriptor unchanged. |
| — | `fn` | `channel_restrictions` | `tagged.rs:567` | The channels a `brst` block (channel blending restrictions) leaves out of blending, as a bit mask: bit `i` for channel `i`. The block is a list of big-endian `u32` channel indices; indices above 31 and a trailing partial index are ignored. |
| — | `fn` | `channel_restrictions_data` | `tagged.rs:573` | The data of a `brst` block for the channels `mask` leaves out ([`channel_restrictions`]); `None` when every channel blends, which Photoshop writes as no block. |
| — | `fn` | `uses_long_length` | `tagged.rs:26` | Returns `true` if `key` uses an 8-byte length in `version`. |
| — | `struct` | `SectionDivider` | `tagged.rs:126` | Section divider setting (`lsct` / `lsdk`). |
| — | `struct` | `TaggedBlock` | `tagged.rs:37` | A tagged block, stored raw.  A file parsed by [`PsdFile::from_source_deferring`](crate::PsdFile::from_source_deferring) may leave a large block's data in the source (`stored`, with `data` empty); equality compares the bytes wherever they are. |

### `text` (11 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_BYTES` | `text/envelope.rs:10` | Maximum encoded envelope size, bounding hostile input and serialized output. |
| — | `fn` | `append_type_layer_data_with_zero_bounds` | `text.rs:95` | Append TySh data with fixed version fields and a zero-bounds suffix.  Writes version 1, six raw transform doubles, text version 50 and descriptor version 16, the text descriptor, warp version 1 and descriptor version 16, the warp descriptor, then sixteen zero bytes. No outer key, length or padding is written. Text, EngineData and warp semantics remain the caller's policy. Both views inherit the finite, stable, acyclic borrowed-writer contract. Existing output is preserved; traversal uses O(depth) heap frames, without an owned model conversion or a full serialized temporary. |
| — | `fn` | `parse_tysh` | `text/envelope.rs:60` | Parses a `TySh` block. |
| — | `fn` | `parse_tysh_text_prefix` | `text/envelope.rs:41` | Recovers the text and raw transform of a `TySh` prefix, even if its descriptor is damaged.  This is PhotoCraft's preservation fallback, not a rendering-ready type layer. It keeps line endings, the trailing paragraph terminator and non-finite transform values verbatim. Callers must validate geometry before rendering. A complete 52-byte prefix is required; a missing, unsupported or malformed text descriptor produces empty text. Warp and bounds are not interpreted. Above [`MAX_BYTES`], the descriptor is not parsed and text is empty, retaining the fixed transform so consumers can preserve the original block without decoding an oversized descriptor. Inputs within that cap retain the shared parser's allocation limits. |
| — | `fn` | `transform_is_safe` | `text/envelope.rs:28` | Whether a type transform can reach rendering. Pixel coordinates use i32 in the originating PhotoCraft consumer, so non-finite and unrepresentable affine terms are rejected (#4758). |
| — | `fn` | `translate_tysh` | `text/envelope.rs:94` | `tysh` moved by (`dx`, `dy`): only the transform's translation changes. The text, its styles, the warp and the trailing bounds (which are in text space) stay byte for byte, so a moved Photoshop type layer keeps everything Photoshop wrote. `None` when the block is too short. |
| — | `fn` | `write_tysh` | `text/envelope.rs:120` | Serializes a `TySh` block. |
| — | `mod` | `envelope` | `text.rs:270` | Editable type-tool envelope with PhotoCraft-compatible recovery and geometry limits. |
| — | `struct` | `TySh` | `text/envelope.rs:14` | Parsed `TySh` contents. |
| — | `struct` | `TypeLayer` | `text.rs:46` | What a type layer says: its text, where it sits and how its first style run looks. |
| — | `struct` | `TypeLayerPrefix` | `text.rs:21` | Raw text prefix of a `TySh` block, before the optional warp and bounds suffix.  Version fields are consumed without validation. Transform and descriptor numbers are retained without normalization; consumers choose their own interpretation. |

### `animation` (10 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `fn` | `frame_info` | `animation.rs:125` | Reads the `FrIn` list from an `AnDs` descriptor. A missing list is not an empty animation. Wrong types, missing frame ids and negative delays return errors. Duplicate ids are retained for the document importer to diagnose rather than being silently overwritten here. |
| — | `fn` | `frame_sets` | `animation.rs:204` | Reads `FSts` without inferring order from frame ids or interpreting loop-related fields. |
| — | `fn` | `layer_frame_states` | `animation.rs:178` | Reads the identifiers and sparse entries of an `mlst` descriptor. This is a syntax view: missing properties stay missing, and duplicate/unresolved references remain available for the importer to validate. The original descriptor remains available to the caller. |
| — | `fn` | `parse_descriptor` | `animation.rs:102` | Parses a version-16 animation descriptor, allowing up to three zero alignment bytes.  Raw payloads should be retained separately for byte-exact writing. This accessor is strict about non-padding trailing bytes and does not guess how to read a future descriptor version. It is shared by `AnDs`, layer `mlst` / `tmln`, and document timeline resource 1075. |
| — | `struct` | `AnimationRecord` | `animation.rs:19` | A record in a `mani` resource. Data includes any padding counted in its stored length. |
| — | `struct` | `AnimationResource` | `animation.rs:39` | The records of a legacy frame-animation plug-in resource, in stored order.  Unknown keys and duplicate records are preserved, not silently collapsed. The observed envelope has no alignment bytes outside record lengths. Unsupported envelopes return an error; callers should keep their original image resource unchanged in that case. |
| — | `struct` | `FrameInfo` | `animation.rs:113` | A frame-definition view. Its id is an opaque signed `long`, not a frame index. |
| — | `struct` | `FrameSet` | `animation.rs:145` | A stored frame set: explicit playback order is separate from the `FrIn` definitions. |
| — | `struct` | `LayerFrameState` | `animation.rs:158` | One sparse layer-state entry from `mlst` / `LaSt`. |
| — | `struct` | `LayerFrameStates` | `animation.rs:168` | A layer's sparse animation states, without attempting to resolve their inheritance. |

### `duotone` (10 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `ALTERNATE_DUOTONE_COLORS` | `duotone.rs:12` | Alternate Duotone Colors image resource. |
| — | `const` | `BLOCK_LEN` | `duotone.rs:10` | Full block size emitted by Photoshop and PhotoCraft. |
| — | `const` | `NO_COLOR` | `duotone.rs:16` | Sentinel for an absent ink or computed overprint colour. |
| — | `enum` | `InkCount` | `duotone.rs:21` | Valid active ink counts for a serialized block. |
| — | `fn` | `alternate_color` | `duotone.rs:94` | Read one raw alternate colour when the resource version/count permits it. |
| — | `fn` | `color_at` | `duotone.rs:49` | Decode a raw colour record at a byte offset, without guessing unknown colour spaces. |
| — | `fn` | `write_block` | `duotone.rs:103` | Serialize four raw slots and explicit trailing policy into a fixed-size block. The typed count cannot be invalid. Reserved bytes and inactive slots are preserved as supplied. |
| — | `struct` | `DuotoneView` | `duotone.rs:56` | Borrowed, validated view over at most four active ink records. No input-sized allocation. |
| — | `struct` | `InkRecord` | `duotone.rs:34` | One fixed-size ink slot, including uninterpreted reserved curve word. |
| — | `type` | `ColorRecord` | `duotone.rs:14` | Raw colour space and four component words, without colour interpretation. |

### `testgen` (10 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MODES` | `testgen.rs:82` | All color modes covered. |
| — | `fn` | `all_cases` | `testgen.rs:383` | Every generated case. |
| — | `fn` | `layered` | `testgen.rs:253` | A layered file exercising masks, nested groups, blend modes, names, empty layers, negative offsets and many tagged blocks. |
| — | `fn` | `merged_only` | `testgen.rs:117` | A flattened file (no layer section) with a patterned merged image. |
| — | `fn` | `mode_channels` | `testgen.rs:64` | Number of channels used for a color mode in generated files. |
| — | `fn` | `mode_depths` | `testgen.rs:72` | Valid depths for a color mode. |
| — | `fn` | `pattern_plane` | `testgen.rs:29` | Deterministic pattern of planar samples for a `w × h` plane. |
| — | `fn` | `sample_descriptor` | `testgen.rs:208` | A sample versioned descriptor as used by `lfx2`/`SoCo`-style blocks. |
| — | `fn` | `small` | `testgen.rs:339` | A tiny layered RGB file (useful for truncation sweeps). |
| — | `struct` | `Case` | `testgen.rs:21` | A named generated file. |

### `aco` (9 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_NAME_UNITS` | `aco.rs:22` | Longest name read or written, in UTF-16 code units (Photoshop's own limit is far lower). |
| — | `const` | `MAX_SWATCHES` | `aco.rs:20` | Most swatches in one file (the counts are 16-bit). |
| — | `enum` | `AcoColor` | `aco.rs:40` | A swatch colour as stored, at full 16-bit precision. |
| — | `fn` | `parse` | `aco.rs:150` | Parse an `.aco` file. Truncated sections, unknown versions and impossible counts are errors; never panics. |
| — | `fn` | `sections_len` | `aco.rs:172` | How many bytes the `.aco` sections at the start of `data` span (what [`parse`] reads), or `None` when they are truncated or the version is unknown. Tells a real `.aco` apart from bytes that only start like one, such as an `.act` whose first colour is `0, 1, x`. |
| — | `fn` | `write` | `aco.rs:201` | Write an `.aco` file: a version 1 section followed by a version 2 section with the names, as Photoshop writes them. Fails when there are more than [`MAX_SWATCHES`] swatches. |
| — | `mod` | `space` | `aco.rs:25` | Colour space ids of the `.aco` colour record. |
| — | `struct` | `AcoFile` | `aco.rs:105` | A parsed `.aco` file. |
| — | `struct` | `AcoSwatch` | `aco.rs:96` | One swatch: a colour and its name (empty in version 1 only files). |

### `engine_data` (9 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `enum` | `Value` | `engine_data.rs:17` | One EngineData value. |
| — | `fn` | `first_style` | `engine_data.rs:478` | The first style run of a parsed EngineData document (see [`TextStyle`]). Missing and non-finite values are `None`; sizes and spacings are clamped to sane bounds. |
| — | `fn` | `minimal` | `engine_data.rs:517` | A minimal EngineData document for a type layer with one style run: the text, one font, its size in points, an RGB fill in 0..1 and the justification ([`TextStyle::justification`]). |
| — | `fn` | `parse` | `engine_data.rs:287` | Parses an EngineData document (the top-level dictionary). |
| — | `fn` | `parse_lossy` | `engine_data.rs:297` | Parses as much of a damaged EngineData document as can be read, for readers that only show the text: a truncated dictionary, array or string keeps what it has, a byte that starts no key is skipped, and a token that is no number becomes a [`Value::Name`]. Garbage gives an empty dictionary. What [`parse`] accepts comes out the same. The result is not meant to be written back. |
| — | `fn` | `write` | `engine_data.rs:303` | Serializes in Photoshop's layout (tab-indented, one key per line). |
| — | `fn` | `write_bare` | `engine_data.rs:312` | Serializes `/key value` pairs without an enclosing dictionary: the layout of the document's `Txt2` block, which a reader wraps in `<< >>` to parse. |
| — | `struct` | `ParseError` | `engine_data.rs:117` | Why an EngineData document did not parse: a message with the byte offset. |
| — | `struct` | `TextStyle` | `engine_data.rs:450` | The character and paragraph attributes of a type layer's first style run: what a reader that shows the text in one style needs. Attributes the run leaves out come from the document's first (normal) style sheet. |

### `merged` (9 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `fn` | `declared_dimensions` | `merged.rs:9` | Dimensions in the fixed header fields, for reporting a preflight limit error. This does not validate the PSD signature or remaining header. |
| — | `fn` | `unpackbits` | `merged.rs:249` | Decode one PackBits row. Truncated packets leave the pre-zeroed remainder unchanged; packets that overrun the output are rejected. Trailing encoded data after the row is ignored. |
| — | `pub-use` | `ChannelRows` | `merged.rs:5` |  |
| — | `pub-use` | `EncodedRow` | `merged.rs:5` |  |
| — | `pub-use` | `EncodedRows` | `merged.rs:5` |  |
| — | `struct` | `ChannelRows` | `merged/rows.rs:19` | A sequential cursor over one selected channel, without a decoded plane allocation. |
| — | `struct` | `EncodedRow` | `merged/rows.rs:28` | A borrowed raw or PackBits row with its declared decoded length. |
| — | `struct` | `EncodedRows` | `merged/rows.rs:9` | Validated locations of the first requested composite channels.  This view allocates no plane or row index. Unselected channel payloads need not be present. |
| — | `struct` | `Merged` | `merged.rs:16` | The file head and merged-composite location. Layer records are not parsed or allocated. |

### `pixels` (9 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `fn` | `f32_to_bytes` | `pixels.rs:30` | Encodes f32 samples as big-endian bytes. |
| — | `fn` | `plane_to_u8` | `pixels.rs:63` | Converts one plane of samples at `depth` to 8-bit. |
| — | `fn` | `samples_f32` | `pixels.rs:20` | Interprets planar big-endian bytes as f32 samples. |
| — | `fn` | `samples_u16` | `pixels.rs:15` | Interprets planar big-endian bytes as u16 samples. |
| — | `fn` | `u16_to_bytes` | `pixels.rs:25` | Encodes u16 samples as big-endian bytes. |
| — | `fn` | `unpack_bits` | `pixels.rs:44` | Expands a 1-bit plane (MSB first, rows padded to bytes) to one byte per pixel (0 or 1). Errors with [`PsdError::LimitExceeded`] when the plane size overflows or cannot be allocated. |
| — | `struct` | `GrayImage` | `pixels.rs:107` | An 8-bit single-channel image (e.g. a layer mask). |
| — | `struct` | `Layer` | `pixels.rs:240` | A borrowed view of a layer with the file context needed to decode it. |
| — | `struct` | `RgbaImage` | `pixels.rs:92` | An 8-bit RGBA image positioned in document coordinates. |

### `guides` (8 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `GUIDES_V2` | `guides.rs:51` | Grid and Guides version 2 resource ID. |
| — | `const` | `GUIDE_IDS` | `guides.rs:53` | Associated guide identifiers resource ID. |
| — | `fn` | `header_v1` | `guides.rs:28` | Encode a legacy resource header. Grid cycles and count are caller supplied. |
| — | `fn` | `ids_count` | `guides.rs:89` | Only the declared entry count in resource 1097; this does not validate its GUID payload. |
| — | `fn` | `parse_v1_prefix` | `guides.rs:39` | Read complete legacy records, preserving the valid prefix on truncation. Matches PhotoCraft recovery: version/grid fields are ignored. Declared counts cannot drive allocation or scanning beyond complete records in the input. |
| — | `fn` | `parse_v2` | `guides.rs:74` | Validate the full declared record region before returning an allocation-free iterator. Returns `None` for an unsupported version, short header or truncated records. Record count cannot cause allocation or work beyond the supplied byte slice. |
| — | `struct` | `GuideV1` | `guides.rs:12` | One legacy Grid and Guides record (resource 1032). Position is signed 1/32 pixel; direction 1 is horizontal, all others vertical. Adapted from PhotoCraft's reader by Brandon Thomas and writer by aiongg. |
| — | `struct` | `GuideV2` | `guides.rs:57` | One version 2 guide record. |

### `adjust` (7 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `enum` | `Adjustment` | `adjust.rs:72` | The adjustment a layer applies. |
| — | `fn` | `brightness_contrast_block` | `adjust.rs:18` | Write the legacy brit block with raw signed brightness and contrast values.  The seven-byte payload retains the reserved value 127 and legacy flag 0. Values are not clamped or normalized; external tagged-block padding is not included. |
| — | `fn` | `effects` | `adjust.rs:197` | Reads the data of an `lfx2` block: the layer effects descriptor. |
| — | `fn` | `exposure_block` | `adjust.rs:31` | Write the version-1 expA block without normalizing its raw floating-point values.  All f32 bits, including NaN payloads and signed zero, are preserved in the fourteen-byte payload. External tagged-block padding is not included. |
| — | `fn` | `hue_saturation_block` | `adjust.rs:44` | Write a version-2 hue2 master adjustment from raw signed values.  Colorize is off, its three values are zero, and all six unused 24-byte color-range records are zero. The payload is exactly 160 bytes, without padding. |
| — | `fn` | `levels_block` | `adjust.rs:57` | Write a version-2 levl composite record followed by 28 default records.  All fields are raw signed values; gamma_hundredths is already converted by the caller. No clamping or normalization is applied. The payload is 292 bytes. |
| — | `fn` | `solid_color` | `adjust.rs:190` | Reads the data of a `SoCo` block: the fill colour as RGB in 0..1 (see [`Descriptor::get_color`]), `None` for a colour model that is not RGB or gray. |

### `grd` (7 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_GRADIENTS` | `grd.rs:14` | Most gradients read from one file. |
| — | `const` | `MAX_STOPS` | `grd.rs:16` | Most stops read per gradient. |
| — | `enum` | `GrdColor` | `grd.rs:20` | A stop colour as stored. |
| — | `fn` | `parse` | `grd.rs:161` | Parses a `.grd` file. |
| — | `fn` | `write` | `grd.rs:188` | Writes a version 5 `.grd` file (RGB / foreground / background stops; used by tests). |
| — | `struct` | `GrdGradient` | `grd.rs:50` | One gradient. |
| — | `struct` | `GrdStop` | `grd.rs:39` | One colour stop. |

### `shc` (7 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_CONTOURS` | `shc.rs:21` | Most contours read from one file. |
| — | `const` | `MAX_NAME_UNITS` | `shc.rs:25` | Longest name read or written, in UTF-16 code units. |
| — | `const` | `MAX_POINTS` | `shc.rs:23` | Most points in one contour (the counts are 16-bit; Photoshop allows far fewer). |
| — | `fn` | `parse` | `shc.rs:74` | Parse an `.shc` file. Bad signatures, unknown versions, truncation and impossible counts are errors; never panics. |
| — | `fn` | `write` | `shc.rs:123` | Write an `.shc` file (every contour as version 2, with its corner flags). Fails when a contour has more than [`MAX_POINTS`] points or there are more than [`MAX_CONTOURS`]. |
| — | `struct` | `ShcContour` | `shc.rs:41` | One named contour. |
| — | `struct` | `ShcPoint` | `shc.rs:30` | One contour point: input (horizontal) and output (vertical), `0..=255`, and whether the curve passes smoothly through it (`false` = a corner). |

### `act` (6 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `COLOR_COUNT` | `act.rs:13` | Colors in a `.act` palette. |
| — | `const` | `PALETTE_LEN` | `act.rs:15` | Palette bytes: 256 RGB triplets. |
| — | `const` | `TRAILER_LEN` | `act.rs:17` | Trailer bytes (color count + transparent index). |
| — | `fn` | `parse` | `act.rs:46` | Parse an `.act` file. Anything but 768 bytes (palette only) or 772 bytes (plus the trailer) is an error; never panics. |
| — | `fn` | `write` | `act.rs:63` | Write an `.act` file: the 256-color palette plus the trailer when `count` or `transparent` is given. Short palettes are padded with black; fails on a palette longer than 256 colors. |
| — | `struct` | `ActFile` | `act.rs:21` | A parsed `.act` file: the full 256-color palette plus the optional trailer, kept verbatim. |

### `annotations` (6 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `fn` | `read` | `annotations.rs:130` | Parse complete framing before exposing records. Borrowed payloads do not allocate. Trailing block bytes are accepted as in the existing PhotoCraft reader. |
| — | `fn` | `write` | `annotations.rs:209` | Combine already-framed records into a version 2.1 block. Unknown record types are preserved byte-exact; malformed text records are refused. |
| — | `fn` | `write_text` | `annotations.rs:180` | Serialize one text record, computing both length fields. Caller supplies raw text bytes and already-mapped colour/coordinates; nothing is truncated. |
| — | `struct` | `Limits` | `annotations.rs:12` | Explicit limits shared by readers and writers. |
| — | `struct` | `Record` | `annotations.rs:62` | A borrowed record, including its original length, padding and unknown fields. |
| — | `struct` | `Text` | `annotations.rs:98` | Wire-level text annotation. Text payload and Pascal strings remain bytes. No text normalisation or application colour/coordinate policy is applied. |

### `csh` (6 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_FILE_BYTES` | `csh.rs:12` | Maximum encoded file size accepted by this reader. |
| — | `const` | `MAX_NAME_UNITS` | `csh.rs:18` | Maximum UTF-16 units in a preset name, including its optional trailing null. |
| — | `const` | `MAX_RECORDS` | `csh.rs:16` | Maximum path records across all presets, not per shape. |
| — | `const` | `MAX_SHAPES` | `csh.rs:14` | Maximum presets in a set. |
| — | `fn` | `parse` | `csh.rs:35` | Read a complete set before callers modify their preset libraries. Unsupported versions, truncated records and excessive aggregate sizes return errors. |
| — | `struct` | `CshShape` | `csh.rs:22` | A named shape with its reference bounds and normalized path records. |

### `header` (6 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_CHANNELS` | `header.rs:9` | Maximum number of channels accepted (spec: 1..=56). |
| — | `const` | `MAX_DIMENSION` | `header.rs:7` | Maximum width/height accepted by the parser (PSB limit). |
| — | `enum` | `ColorMode` | `header.rs:45` | Document color mode. |
| — | `enum` | `Version` | `header.rs:14` | File format version. |
| — | `fn` | `row_bytes` | `header.rs:188` | Bytes per row for `width` samples at `depth` bits. |
| — | `struct` | `Header` | `header.rs:109` | The 26-byte file header. |

### `metadata` (6 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `fn` | `layer_xmp` | `metadata.rs:111` | The XMP packet stored on a layer whose `shmd` block data is `shmd`, or `None` when it has none (or the block can't be read). |
| — | `fn` | `parse_shmd` | `metadata.rs:52` | Parses `shmd` block data. |
| — | `fn` | `put_layer_xmp` | `metadata.rs:143` | `shmd` block data (`shmd`, or a new block when `None`) with `xmp` as the layer's XMP packet, written as Photoshop writes it: it replaces an existing packet in place, or is appended to the `cust` descriptor (a new `cust` item when there is none). An unreadable block is an error, so the caller never replaces data it couldn't read. |
| — | `fn` | `take_layer_xmp` | `metadata.rs:122` | Splits a layer's XMP packet out of its `shmd` block data: the packet, and the block without it (`None` when nothing is left). `None` when the block holds no packet, so the caller keeps the original bytes. A `cust` item left empty is dropped, the other items are kept as stored. |
| — | `fn` | `write_shmd` | `metadata.rs:73` | Serializes `shmd` block data. |
| — | `struct` | `MetadataItem` | `metadata.rs:16` | One `shmd` item. |

### `tbr` (6 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_BYTES` | `tbr.rs:18` | The largest preset read. A preset with every tool is about 3 KiB. |
| — | `enum` | `Shortcut` | `tbr.rs:25` | A tool's shortcut in a preset. |
| — | `fn` | `read` | `tbr.rs:153` | Read a preset. The file must be one whole descriptor of at most [`MAX_BYTES`] whose `tlst` and `oflt` are lists of groups; anything else is an error. A group entry that isn't an object with an integer `toolKey` is skipped. A flag or number that is missing or of another type reads as its [`Default`]. |
| — | `fn` | `write` | `tbr.rs:99` | Write a preset: the 11 keys in their order, each tool as `{toolKey, keyboardShortcut}`, and `keyboardShortcut` only for a [`Shortcut::Text`].  A preset [`read`] would refuse is an error instead: a list with more groups, or a group with more tools, than [`read`] takes, or bytes over [`MAX_BYTES`]. |
| — | `struct` | `Tool` | `tbr.rs:36` | One tool in a group. |
| — | `struct` | `ToolbarPreset` | `tbr.rs:46` | A toolbar preset. [`Default`] is the values a preset holds when nothing is set: version 1, every Show toggle on, the other flags off, both lists empty. |

### `asl` (5 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_STYLES` | `asl.rs:28` | Most styles read from one file. |
| — | `fn` | `parse` | `asl.rs:89` | Parses an `.asl` style library. |
| — | `fn` | `write` | `asl.rs:126` | Writes a version 3 `.asl` style library. |
| — | `struct` | `AslFile` | `asl.rs:43` | A parsed style library. |
| — | `struct` | `AslStyle` | `asl.rs:32` | One style of a library. |

### `builder` (5 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `enum` | `PixelData` | `builder.rs:21` | Interleaved pixel data with alpha. CMYK values are *ink amounts* (0 = no ink); the builder stores them inverted as Photoshop does. |
| — | `struct` | `GroupSpec` | `builder.rs:199` | A group (folder). |
| — | `struct` | `LayerSpec` | `builder.rs:146` | A raster layer. |
| — | `struct` | `MaskSpec` | `builder.rs:133` | A layer mask given as 8-bit samples. |
| — | `struct` | `PsdBuilder` | `builder.rs:254` | Builds [`PsdFile`]s. Layers are pushed bottom-to-top. |

### `channel_resources` (5 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `fn` | `alternate_spot_colors` | `channel_resources.rs:63` | Iterate available complete 14-byte records up to the resource's declared u16 count.  Short headers, absent declared records and trailing partial bytes are tolerated exactly as in the original importer. No allocation is derived from an untrusted count. |
| — | `fn` | `display_info` | `channel_resources.rs:40` | Iterate complete DisplayInfo records without allocating.  `versioned` selects resource 1077 (skip four version bytes, 13-byte records), otherwise resource 1007 (14-byte records, ignoring each padding byte). A short version header or incomplete final record yields no corresponding record. |
| — | `fn` | `pascal_names` | `channel_resources.rs:75` | Encode unpadded legacy Pascal channel names (resource 1006).  Each name is encoded with [`crate::resources::encode_legacy_name`] (printable ASCII, max 255 bytes) and prefixed with its 1-byte length without per-string padding. |
| — | `struct` | `AlternateSpotColor` | `channel_resources.rs:50` | One Alternate Spot Colors record, retaining unknown colour spaces. |
| — | `struct` | `DisplayInfo` | `channel_resources.rs:11` | One 13-byte DisplayInfo record, without document-specific colour interpretation. |

### `displace_map` (5 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `MAX_MAP_PIXELS` | `displace_map.rs:8` | Maximum supported decoded pixel count (8K by 8K). |
| — | `fn` | `parse_map` | `displace_map.rs:25` | Parses an embedded displacement map; `None` for any other mode, a zero or oversized map, or a blob shorter than the header plus both planes. |
| — | `fn` | `write_map` | `displace_map.rs:42` | Writes a mode-3 payload from exact-sized 8-bit planes, without padding. Returns `None` for empty/oversized dimensions, mismatched planes or allocation failure. Callers retain their own (possibly lower) embedding and image-conversion budgets. |
| — | `fn` | `write_map_iter` | `displace_map.rs:49` | Writes exact-sized sample iterators without allocating intermediate planes. Iterators must terminate after exactly width times height samples; extra or missing samples are rejected. At most that many samples plus one are consumed per plane. |
| — | `struct` | `EmbeddedMap` | `displace_map.rs:12` | A parsed embedded map: size and the two 8-bit planes (borrowed from the blob). |

### `float` (5 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `DECODE_BUDGET` | `float.rs:26` | What one decode may hold in memory at once: 4 GiB, 1 GiB where pointers are 32 bits wide. |
| — | `const` | `MAX_DECODE_PIXELS` | `float.rs:23` | The most pixels one decoded image (the composite, a layer or a mask) may have: 2^28, for example 16 384 × 16 384, 4 GiB as float RGBA. |
| — | `fn` | `lab_to_srgb` | `float.rs:107` | CIE L*a*b* (D50; L* 0..100, a* and b* about −128..127) to sRGB (D65 through the Bradford-adapted matrix), encoded and clamped to 0..1. |
| — | `fn` | `srgb_encode` | `float.rs:101` | The sRGB encoding of a linear value. |
| — | `struct` | `FloatImage` | `float.rs:37` | Decoded pixels: straight (unpremultiplied) RGBA in 0..1, row-major. |

### `hdr` (5 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `EXTRA_KEY` | `hdr.rs:19` | Key of the record current Photoshop versions append after the toning record. |
| — | `const` | `TONING_KEY` | `hdr.rs:17` | Key of the HDR toning record. |
| — | `fn` | `color_mode_data_for_depth` | `hdr.rs:72` | The Color Mode Data a writer should emit for a file of `depth` bits per channel when it has nothing of its own to keep: the default HDR toning records for 32-bit files, nothing otherwise (indexed and duotone data come from the document). |
| — | `fn` | `default_toning_data` | `hdr.rs:29` | The Color Mode Data Photoshop writes for a new 32-bit document: a version 3 `hdrt` record (method 2, preset "Linear", an identity toning curve) followed by a version 6 `hdra` record. 110 bytes. |
| — | `fn` | `is_toning_data` | `hdr.rs:22` | `true` if `data` (a file's Color Mode Data) starts with an HDR toning record. |

### `source` (4 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `struct` | `FileSource` | `source.rs:84` | An open file read at offsets (`pread` on Unix, `seek_read` on Windows), with its length taken when it was opened. Reads from several threads at once need no lock. |
| — | `struct` | `Source` | `source.rs:158` | A shared [`ReadAt`]: what [`Stored`] ranges point into. Two handles are equal when they are the same source. |
| — | `struct` | `Stored` | `source.rs:207` | Encoded bytes left in their [`Source`] by a lazy parse: `len` bytes at `offset`. |
| — | `trait` | `ReadAt` | `source.rs:20` | Bytes that can be read at any offset, from any thread.  Implemented for byte buffers and, on native targets, for [`std::fs::File`] (as [`FileSource`]). The source must not change while a file parsed from it is in use: a [`Stored`] range is an offset into it. |

### `file` (3 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `enum` | `LayerInfoPlacement` | `file.rs:20` | Where the layer info was stored in the file. |
| — | `struct` | `GlobalLayerMask` | `file.rs:41` | Global layer mask info, stored raw with typed accessors. |
| ✓ | `struct` | `PsdFile` | `file.rs:83` | A complete PSD/PSB file.  `PsdFile::from_bytes(b)?.to_bytes()? == b` for unmodified well-formed files, and `from_bytes(to_bytes(f)) == f` for any model `f` not marked [`Self::write_as_psb`] (a marked one reads back as the PSB it was written as). |

### `filter_effects` (3 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `struct` | `EffectsPlane` | `filter_effects.rs:35` | One compressed plane of a filter-effects item. |
| — | `struct` | `FilterEffects` | `filter_effects.rs:98` | A parsed `FEid`/`FXid` block. |
| — | `struct` | `FilterEffectsItem` | `filter_effects.rs:69` | The cache of one smart object's filters. |

### `flat` (3 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `enum` | `Samples` | `flat.rs:6` | Display-encoded samples, interleaved by pixel. |
| — | `fn` | `write` | `flat.rs:29` | Serialize a flat PSD. Input channels are gray, gray-alpha, RGB or RGBA; alpha is discarded. Eight-bit rows use PackBits; sixteen-bit samples are stored raw and big-endian. The output buffer and one eight-bit row are held at once; there is no image-sized pixel copy. |
| — | `struct` | `Metadata` | `flat.rs:15` | Optional resources embedded in a flat PSD. |

### `head` (3 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `fn` | `sniff` | `head.rs:128` | `true` if `data` starts with the signature of a PSD or PSB file. |
| — | `struct` | `Head` | `head.rs:69` | The first three sections of a file. The same values [`crate::PsdFile`] holds in its fields of the same names. |
| — | `struct` | `HeadView` | `head.rs:27` | A zero-copy view of a PSD/PSB head.  The header and section lengths are validated eagerly. Colour-mode data and resource records remain borrowed from the input; [`HeadView::resources`] validates one resource at a time and stops at the first malformed record. This avoids cloning unknown or attacker-sized resource payloads and lets callers keep valid records that precede a damaged one. |

### `slices` (3 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `const` | `SLICES` | `slices.rs:20` | Resource id of the slices resource. |
| — | `struct` | `SliceRecord` | `slices.rs:25` | One slice record. |
| — | `struct` | `SlicesResource` | `slices.rs:65` | The whole slices resource. |

### `error` (2 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `enum` | `PsdError` | `error.rs:11` | Errors produced while parsing, decoding, encoding or writing PSD/PSB data.  Parsers never panic on malformed input; every failure is reported through this type. |
| — | `type` | `Result` | `error.rs:76` | Convenience alias. |

### `unicode_names` (2 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `fn` | `records` | `unicode_names.rs:12` | Iterate complete records as borrowed big-endian UTF-16 byte slices.  A record starts with a big-endian `u32` code-unit count. Empty records are retained. An incomplete count, truncated record or arithmetic overflow ends the list, preserving preceding complete records. No allocation is driven by the declared count, and bytes after a malformed record are not interpreted as new records. |
| — | `fn` | `write` | `unicode_names.rs:28` | Encode counted NUL-terminated big-endian UTF-16 name records (resource 1045). |

### `blend` (1 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| ✓ | `enum` | `BlendMode` | `blend.rs:7` | Photoshop blend mode keys. |

### `image_data` (1 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `struct` | `ImageData` | `image_data.rs:19` | The merged image: compression plus the encoded bytes of all channels (to the end of the file), kept verbatim.  As with [`crate::ChannelData`], a file parsed by [`PsdFile::from_source`](crate::PsdFile::from_source) may leave the bytes in the source (`stored`, with `data` empty); equality compares the bytes wherever they are. |

### `preview` (1 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `struct` | `Preview` | `preview.rs:17` | A preview picture: RGBA, 8 bits per channel, row-major, opaque. A transparent document's merged image is stored matted with white, so the picture is the document over white. |

### `rows` (1 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| — | `struct` | `RowDecoder` | `rows.rs:67` | Decodes bands of rows of one channel: see the [module docs](self). |

### `tree` (1 items)
| Status | Kind | Name | Location | Docstring |
|---|---|---|---|---|
| ✓ | `enum` | `LayerNode` | `tree.rs:13` | A node of the layer tree. Children are in file order (bottom-to-top). |

