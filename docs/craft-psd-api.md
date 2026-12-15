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

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `mod` | `abr` | `lib.rs:52` |
| — | `mod` | `aco` | `lib.rs:53` |
| — | `mod` | `act` | `lib.rs:54` |
| — | `mod` | `adjust` | `lib.rs:55` |
| — | `mod` | `animation` | `lib.rs:56` |
| — | `mod` | `annotations` | `lib.rs:57` |
| — | `mod` | `ase` | `lib.rs:58` |
| — | `mod` | `asl` | `lib.rs:59` |
| — | `mod` | `atn` | `lib.rs:60` |
| — | `mod` | `blend` | `lib.rs:61` |
| — | `mod` | `builder` | `lib.rs:62` |
| — | `mod` | `channel_resources` | `lib.rs:63` |
| — | `mod` | `compression` | `lib.rs:65` |
| — | `mod` | `csh` | `lib.rs:66` |
| — | `mod` | `descriptor` | `lib.rs:67` |
| — | `mod` | `displace_map` | `lib.rs:68` |
| — | `mod` | `duotone` | `lib.rs:69` |
| — | `mod` | `engine_data` | `lib.rs:70` |
| — | `mod` | `error` | `lib.rs:71` |
| — | `mod` | `file` | `lib.rs:72` |
| — | `mod` | `filter_effects` | `lib.rs:73` |
| — | `mod` | `fixtures` | `lib.rs:75` |
| — | `mod` | `flat` | `lib.rs:76` |
| — | `mod` | `float` | `lib.rs:77` |
| — | `mod` | `grd` | `lib.rs:78` |
| — | `mod` | `guides` | `lib.rs:79` |
| — | `mod` | `hdr` | `lib.rs:80` |
| — | `mod` | `head` | `lib.rs:81` |
| — | `mod` | `header` | `lib.rs:82` |
| — | `mod` | `image_data` | `lib.rs:83` |
| — | `mod` | `layer` | `lib.rs:85` |
| — | `mod` | `merged` | `lib.rs:87` |
| — | `mod` | `metadata` | `lib.rs:88` |
| — | `mod` | `path` | `lib.rs:89` |
| — | `mod` | `patterns` | `lib.rs:90` |
| — | `mod` | `pixels` | `lib.rs:91` |
| — | `mod` | `preview` | `lib.rs:92` |
| — | `mod` | `resources` | `lib.rs:93` |
| — | `mod` | `rows` | `lib.rs:94` |
| — | `mod` | `shc` | `lib.rs:95` |
| — | `mod` | `slices` | `lib.rs:96` |
| — | `mod` | `smart` | `lib.rs:97` |
| — | `mod` | `source` | `lib.rs:98` |
| — | `mod` | `tagged` | `lib.rs:99` |
| — | `mod` | `tbr` | `lib.rs:100` |
| — | `mod` | `testgen` | `lib.rs:104` |
| — | `mod` | `text` | `lib.rs:105` |
| — | `mod` | `tiff` | `lib.rs:106` |
| — | `mod` | `tree` | `lib.rs:107` |
| — | `mod` | `unicode_names` | `lib.rs:108` |
| ✓ | `pub-use` | `BlendMode` | `lib.rs:110` |
| — | `pub-use` | `BlendingRanges` | `lib.rs:120` |
| — | `pub-use` | `BlockData` | `lib.rs:128` |
| — | `pub-use` | `ChannelData` | `lib.rs:120` |
| — | `pub-use` | `ColorMode` | `lib.rs:118` |
| — | `pub-use` | `Compression` | `lib.rs:112` |
| — | `pub-use` | `Descriptor` | `lib.rs:113` |
| — | `pub-use` | `FileSource` | `lib.rs:126` |
| — | `pub-use` | `FloatImage` | `lib.rs:116` |
| — | `pub-use` | `GlobalLayerMask` | `lib.rs:115` |
| — | `pub-use` | `GrayImage` | `lib.rs:121` |
| — | `pub-use` | `GroupSpec` | `lib.rs:111` |
| — | `pub-use` | `Head` | `lib.rs:117` |
| — | `pub-use` | `HeadView` | `lib.rs:117` |
| — | `pub-use` | `Header` | `lib.rs:118` |
| — | `pub-use` | `ImageData` | `lib.rs:119` |
| — | `pub-use` | `ImageResource` | `lib.rs:123` |
| — | `pub-use` | `ImageResourceView` | `lib.rs:123` |
| — | `pub-use` | `Layer` | `lib.rs:121` |
| — | `pub-use` | `LayerFlags` | `lib.rs:120` |
| — | `pub-use` | `LayerInfo` | `lib.rs:120` |
| — | `pub-use` | `LayerInfoPlacement` | `lib.rs:115` |
| — | `pub-use` | `LayerMask` | `lib.rs:120` |
| ✓ | `pub-use` | `LayerNode` | `lib.rs:129` |
| ✓ | `pub-use` | `LayerRecord` | `lib.rs:120` |
| — | `pub-use` | `LayerSpec` | `lib.rs:111` |
| — | `pub-use` | `MaskData` | `lib.rs:120` |
| — | `pub-use` | `MaskParameters` | `lib.rs:120` |
| — | `pub-use` | `MaskSpec` | `lib.rs:111` |
| — | `pub-use` | `PixelData` | `lib.rs:111` |
| — | `pub-use` | `PlaneLayout` | `lib.rs:112` |
| — | `pub-use` | `Preview` | `lib.rs:122` |
| — | `pub-use` | `PsdBuilder` | `lib.rs:111` |
| — | `pub-use` | `PsdError` | `lib.rs:114` |
| ✓ | `pub-use` | `PsdFile` | `lib.rs:115` |
| — | `pub-use` | `ReadAt` | `lib.rs:127` |
| — | `pub-use` | `RealMask` | `lib.rs:120` |
| ✓ | `pub-use` | `Rect` | `lib.rs:120` |
| — | `pub-use` | `ResolutionInfo` | `lib.rs:123` |
| — | `pub-use` | `ResourceData` | `lib.rs:123` |
| — | `pub-use` | `ResourceIter` | `lib.rs:123` |
| — | `pub-use` | `Result` | `lib.rs:114` |
| — | `pub-use` | `RgbaImage` | `lib.rs:121` |
| — | `pub-use` | `RowDecoder` | `lib.rs:124` |
| — | `pub-use` | `SectionDivider` | `lib.rs:128` |
| — | `pub-use` | `SectionType` | `lib.rs:128` |
| — | `pub-use` | `Source` | `lib.rs:127` |
| — | `pub-use` | `Stored` | `lib.rs:127` |
| — | `pub-use` | `TaggedBlock` | `lib.rs:128` |
| — | `pub-use` | `Version` | `lib.rs:118` |
| — | `pub-use` | `VersionedDescriptor` | `lib.rs:113` |

### `atn` (28 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_ACTIONS` | `atn.rs:52` |
| — | `const` | `MAX_ITEMS` | `atn.rs:54` |
| — | `const` | `MAX_SETS` | `atn/sets.rs:12` |
| — | `const` | `MAX_TOTAL_ACTIONS` | `atn/sets.rs:14` |
| — | `const` | `MAX_TOTAL_ITEMS` | `atn/sets.rs:16` |
| — | `const` | `VERSION` | `atn.rs:50` |
| — | `enum` | `AtnEvent` | `atn.rs:247` |
| — | `fn` | `parse` | `atn.rs:370` |
| — | `fn` | `parse_sets` | `atn/sets.rs:52` |
| — | `fn` | `parse_sets_with_encoding` | `atn/sets.rs:58` |
| — | `fn` | `parse_sets_with_spans` | `atn/sets.rs:66` |
| — | `fn` | `parse_with_encoding` | `atn.rs:377` |
| — | `fn` | `write` | `atn.rs:547` |
| — | `fn` | `write_sets` | `atn/sets.rs:115` |
| — | `pub-use` | `MAX_SETS` | `atn.rs:47` |
| — | `pub-use` | `MAX_TOTAL_ACTIONS` | `atn.rs:47` |
| — | `pub-use` | `MAX_TOTAL_ITEMS` | `atn.rs:47` |
| — | `pub-use` | `parse_sets` | `atn.rs:47` |
| — | `pub-use` | `parse_sets_with_encoding` | `atn.rs:47` |
| — | `pub-use` | `parse_sets_with_spans` | `atn.rs:47` |
| — | `pub-use` | `write_sets` | `atn.rs:47` |
| — | `struct` | `AtnAction` | `atn.rs:169` |
| — | `struct` | `AtnActionSpan` | `atn.rs:86` |
| — | `struct` | `AtnFile` | `atn.rs:123` |
| — | `struct` | `AtnItem` | `atn.rs:189` |
| — | `struct` | `AtnItemSpan` | `atn.rs:111` |
| — | `struct` | `AtnSetSpan` | `atn.rs:69` |
| — | `struct` | `SpannedAtnArchive` | `atn.rs:60` |

### `tiff` (26 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `FILTER_MASK_DEFAULT` | `tiff/layered.rs:35` |
| — | `const` | `SIGNATURE` | `tiff.rs:56` |
| — | `const` | `SIGNATURE_PSB` | `tiff.rs:58` |
| — | `const` | `TAG_IMAGE_RESOURCES` | `tiff/layered.rs:31` |
| — | `const` | `TAG_IMAGE_SOURCE_DATA` | `tiff/layered.rs:29` |
| — | `enum` | `ByteOrder` | `tiff.rs:41` |
| — | `fn` | `alpha_identifiers` | `tiff/layered.rs:268` |
| — | `fn` | `ifd_channel_resources` | `tiff/layered.rs:216` |
| — | `fn` | `interleaved_to_planar` | `tiff/layered.rs:333` |
| — | `fn` | `layer_info_key` | `tiff.rs:61` |
| — | `fn` | `photoshop_layer_blocks` | `tiff/layered.rs:127` |
| — | `fn` | `planar_to_interleaved` | `tiff/layered.rs:354` |
| — | `fn` | `resources_from_bytes` | `tiff.rs:298` |
| — | `fn` | `resources_to_bytes` | `tiff.rs:323` |
| — | `fn` | `strip_foreign_order_blocks` | `tiff/layered.rs:175` |
| — | `fn` | `swap_plane` | `tiff/layered.rs:373` |
| — | `fn` | `transcode_blocks` | `tiff/transcode.rs:4` |
| — | `fn` | `transcode_blocks_after` | `tiff/transcode.rs:11` |
| — | `fn` | `transcode_layer_info` | `tiff/transcode.rs:21` |
| — | `fn` | `transcode_resources` | `tiff/transcode.rs:28` |
| — | `mod` | `ids` | `tiff/layered.rs:38` |
| — | `mod` | `layered` | `tiff.rs:333` |
| — | `mod` | `transcode` | `tiff.rs:341` |
| — | `struct` | `IfdChannels` | `tiff/layered.rs:199` |
| — | `struct` | `ImageSourceData` | `tiff.rs:72` |
| — | `struct` | `StrippedBlock` | `tiff/layered.rs:161` |

### `descriptor` (21 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_DEPTH` | `descriptor.rs:14` |
| — | `const` | `STRING_IDS` | `descriptor.rs:72` |
| — | `enum` | `Id` | `descriptor.rs:78` |
| — | `enum` | `IdRef` | `descriptor/borrowed.rs:10` |
| — | `enum` | `ReferenceItem` | `descriptor.rs:149` |
| — | `enum` | `ReferenceRef` | `descriptor/borrowed.rs:82` |
| — | `enum` | `UnicodeRef` | `descriptor/borrowed.rs:18` |
| — | `enum` | `Value` | `descriptor.rs:201` |
| — | `enum` | `ValueRef` | `descriptor/borrowed.rs:50` |
| — | `fn` | `append_descriptor` | `descriptor/borrowed.rs:269` |
| — | `mod` | `borrowed` | `descriptor.rs:10` |
| — | `struct` | `Class` | `descriptor.rs:129` |
| — | `struct` | `ClassRef` | `descriptor/borrowed.rs:26` |
| — | `struct` | `Descriptor` | `descriptor.rs:282` |
| — | `struct` | `ObjectArray` | `descriptor.rs:272` |
| — | `struct` | `ParseLimits` | `descriptor.rs:23` |
| — | `struct` | `UnicodeString` | `descriptor.rs:40` |
| — | `struct` | `VersionedDescriptor` | `descriptor.rs:370` |
| — | `trait` | `DescriptorView` | `descriptor/borrowed.rs:33` |
| — | `trait` | `ReferencesView` | `descriptor/borrowed.rs:45` |
| — | `trait` | `ValuesView` | `descriptor/borrowed.rs:40` |

### `smart` (21 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_BAKE_PIXELS` | `smart.rs:34` |
| — | `fn` | `contains_linked_record` | `smart.rs:836` |
| — | `fn` | `copy_linked_record` | `smart.rs:850` |
| — | `fn` | `embedded_file_header` | `smart.rs:617` |
| — | `fn` | `encode_embedded_file` | `smart.rs:655` |
| — | `fn` | `file_type` | `smart.rs:640` |
| — | `fn` | `is_linked_layer_key` | `smart.rs:523` |
| — | `fn` | `iter_linked_records` | `smart.rs:741` |
| — | `fn` | `linked_files` | `smart.rs:530` |
| — | `fn` | `linked_records` | `smart.rs:734` |
| — | `fn` | `linked_uuids` | `smart.rs:758` |
| — | `fn` | `rebuild_linked_block` | `smart.rs:765` |
| — | `fn` | `select_linked_records` | `smart.rs:787` |
| — | `fn` | `square_to_quad` | `smart.rs:333` |
| — | `pub-use` | `PlacedLayerOptions` | `smart.rs:30` |
| — | `struct` | `EmbeddedFileHeader` | `smart.rs:594` |
| — | `struct` | `LinkedFile` | `smart.rs:509` |
| — | `struct` | `LinkedRecord` | `smart.rs:680` |
| — | `struct` | `PlacedLayerOptions` | `smart/write.rs:12` |
| — | `struct` | `SmartObject` | `smart.rs:355` |
| — | `struct` | `Warp` | `smart.rs:38` |

### `compression` (15 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_DECODED_BYTES` | `compression.rs:58` |
| — | `enum` | `Compression` | `compression.rs:63` |
| — | `enum` | `PlaneStream` | `compression.rs:795` |
| — | `fn` | `decode_planes` | `compression.rs:372` |
| — | `fn` | `encode_planes` | `compression.rs:413` |
| — | `fn` | `predict` | `compression.rs:901` |
| — | `fn` | `read_rle_row_counts` | `compression.rs:519` |
| — | `fn` | `unpredict` | `compression.rs:968` |
| — | `fn` | `unpredict_with_scratch` | `compression.rs:984` |
| — | `fn` | `zip_compress` | `compression.rs:631` |
| — | `fn` | `zip_decompress` | `compression.rs:729` |
| — | `fn` | `zip_decompress_up_to` | `compression.rs:761` |
| — | `mod` | `packbits` | `compression.rs:103` |
| — | `struct` | `PlaneLayout` | `compression.rs:328` |
| — | `struct` | `ZlibEncoder` | `compression.rs:18` |

### `layer` (15 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `CHANNEL_REAL_USER_MASK` | `layer.rs:19` |
| — | `const` | `CHANNEL_TRANSPARENCY` | `layer.rs:14` |
| — | `const` | `CHANNEL_USER_MASK` | `layer.rs:16` |
| — | `const` | `MAX_LAYER_CHANNELS` | `layer.rs:22` |
| — | `enum` | `MaskData` | `layer.rs:335` |
| — | `struct` | `BlendRange` | `layer.rs:357` |
| — | `struct` | `BlendingRanges` | `layer.rs:350` |
| — | `struct` | `ChannelData` | `layer.rs:387` |
| — | `struct` | `LayerFlags` | `layer.rs:85` |
| — | `struct` | `LayerInfo` | `layer.rs:730` |
| — | `struct` | `LayerMask` | `layer.rs:172` |
| ✓ | `struct` | `LayerRecord` | `layer.rs:481` |
| — | `struct` | `MaskParameters` | `layer.rs:143` |
| — | `struct` | `RealMask` | `layer.rs:160` |
| ✓ | `struct` | `Rect` | `layer.rs:27` |

### `ase` (14 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_GROUPS` | `ase.rs:36` |
| — | `const` | `MAX_NAME_UNITS` | `ase.rs:38` |
| — | `const` | `MAX_SWATCHES` | `ase.rs:34` |
| — | `const` | `SIGNATURE` | `ase.rs:32` |
| — | `const` | `UNNAMED_GROUP` | `ase.rs:219` |
| — | `enum` | `AseColor` | `ase.rs:49` |
| — | `enum` | `AseEntry` | `ase.rs:110` |
| — | `enum` | `AseKind` | `ase.rs:70` |
| — | `fn` | `parse` | `ase.rs:298` |
| — | `fn` | `sniff` | `ase.rs:173` |
| — | `fn` | `write` | `ase.rs:409` |
| — | `struct` | `AseFile` | `ase.rs:124` |
| — | `struct` | `AseSwatch` | `ase.rs:99` |
| — | `struct` | `UniqueNames` | `ase.rs:182` |

### `patterns` (13 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_PAT_PATTERNS` | `patterns.rs:610` |
| — | `fn` | `block_has_user_mask` | `patterns.rs:548` |
| — | `fn` | `block_key` | `patterns.rs:601` |
| — | `fn` | `mode_channels` | `patterns.rs:99` |
| — | `fn` | `parse_pat_file` | `patterns.rs:613` |
| — | `fn` | `parse_pattern_block` | `patterns.rs:501` |
| — | `fn` | `parse_pattern_block_with` | `patterns.rs:507` |
| — | `fn` | `pattern_block_memory` | `patterns.rs:526` |
| — | `fn` | `write_pat_file` | `patterns.rs:633` |
| — | `fn` | `write_pattern_block` | `patterns.rs:588` |
| — | `struct` | `PatternBudget` | `patterns.rs:44` |
| — | `struct` | `PatternMemory` | `patterns.rs:199` |
| — | `struct` | `PsdPattern` | `patterns.rs:77` |

### `resources` (13 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `enum` | `ResourceData` | `resources.rs:375` |
| — | `fn` | `decode_resource_name` | `resources.rs:55` |
| — | `fn` | `encode_legacy_name` | `resources.rs:49` |
| — | `fn` | `encode_resource_name` | `resources.rs:62` |
| — | `fn` | `unique_exif_xmp` | `resources.rs:419` |
| — | `fn` | `version_info_resource` | `resources.rs:520` |
| — | `mod` | `ids` | `resources.rs:10` |
| — | `struct` | `ImageResource` | `resources.rs:83` |
| — | `struct` | `ImageResourceView` | `resources.rs:99` |
| — | `struct` | `ResolutionInfo` | `resources.rs:221` |
| — | `struct` | `ResourceIter` | `resources.rs:144` |
| — | `struct` | `Thumbnail` | `resources.rs:320` |
| — | `struct` | `VersionInfo` | `resources.rs:278` |

### `abr` (12 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_BRUSHES` | `abr.rs:45` |
| — | `const` | `MAX_EDGE` | `abr.rs:43` |
| — | `const` | `MAX_FOLDER_DEPTH` | `abr.rs:335` |
| — | `const` | `MAX_TOTAL_BYTES` | `abr.rs:50` |
| — | `enum` | `LegacyTip` | `abr.rs:81` |
| — | `fn` | `parse` | `abr.rs:495` |
| — | `fn` | `write_v12` | `abr.rs:535` |
| — | `fn` | `write_v6` | `abr.rs:588` |
| — | `fn` | `write_v6_folders` | `abr.rs:637` |
| — | `struct` | `AbrFile` | `abr.rs:112` |
| — | `struct` | `AbrSample` | `abr.rs:55` |
| — | `struct` | `LegacyBrush` | `abr.rs:99` |

### `fixtures` (11 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `LAYERED_20MP` | `fixtures.rs:301` |
| — | `const` | `LAYOUT_150` | `fixtures.rs:305` |
| — | `const` | `PSB_4GB` | `fixtures.rs:86` |
| — | `const` | `PSB_CASES` | `fixtures.rs:72` |
| — | `const` | `PSD_2GB` | `fixtures.rs:68` |
| — | `const` | `PSD_MAX_FILE_BYTES` | `fixtures.rs:29` |
| — | `const` | `PSD_MAX_SIDE` | `fixtures.rs:31` |
| — | `fn` | `sample` | `fixtures.rs:35` |
| — | `struct` | `Grid` | `fixtures.rs:288` |
| — | `struct` | `GridLayer` | `fixtures.rs:309` |
| — | `struct` | `Streamed` | `fixtures.rs:45` |

### `path` (11 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `RECORD_LEN` | `path.rs:19` |
| — | `fn` | `clipping_path_name` | `path.rs:258` |
| — | `fn` | `clipping_path_resource` | `path.rs:265` |
| — | `fn` | `f64_to_fixed` | `path.rs:109` |
| — | `fn` | `fixed_to_f64` | `path.rs:104` |
| — | `mod` | `selector` | `path.rs:22` |
| — | `struct` | `PathData` | `path.rs:115` |
| — | `struct` | `PathRecord` | `path.rs:45` |
| — | `struct` | `PsdKnot` | `path.rs:80` |
| — | `struct` | `PsdSubpath` | `path.rs:93` |
| — | `struct` | `VectorMaskBlock` | `path.rs:218` |

### `tagged` (11 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `PSB_LONG_KEYS` | `tagged.rs:20` |
| — | `enum` | `BlockData` | `tagged.rs:138` |
| — | `enum` | `SectionType` | `tagged.rs:82` |
| — | `fn` | `append_layer_effects_data` | `tagged.rs:695` |
| — | `fn` | `append_smart_object_data` | `tagged.rs:714` |
| — | `fn` | `append_solid_color_data` | `tagged.rs:704` |
| — | `fn` | `channel_restrictions` | `tagged.rs:567` |
| — | `fn` | `channel_restrictions_data` | `tagged.rs:573` |
| — | `fn` | `uses_long_length` | `tagged.rs:26` |
| — | `struct` | `SectionDivider` | `tagged.rs:126` |
| — | `struct` | `TaggedBlock` | `tagged.rs:37` |

### `text` (11 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_BYTES` | `text/envelope.rs:10` |
| — | `fn` | `append_type_layer_data_with_zero_bounds` | `text.rs:95` |
| — | `fn` | `parse_tysh` | `text/envelope.rs:60` |
| — | `fn` | `parse_tysh_text_prefix` | `text/envelope.rs:41` |
| — | `fn` | `transform_is_safe` | `text/envelope.rs:28` |
| — | `fn` | `translate_tysh` | `text/envelope.rs:94` |
| — | `fn` | `write_tysh` | `text/envelope.rs:120` |
| — | `mod` | `envelope` | `text.rs:270` |
| — | `struct` | `TySh` | `text/envelope.rs:14` |
| — | `struct` | `TypeLayer` | `text.rs:46` |
| — | `struct` | `TypeLayerPrefix` | `text.rs:21` |

### `animation` (10 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `fn` | `frame_info` | `animation.rs:125` |
| — | `fn` | `frame_sets` | `animation.rs:204` |
| — | `fn` | `layer_frame_states` | `animation.rs:178` |
| — | `fn` | `parse_descriptor` | `animation.rs:102` |
| — | `struct` | `AnimationRecord` | `animation.rs:19` |
| — | `struct` | `AnimationResource` | `animation.rs:39` |
| — | `struct` | `FrameInfo` | `animation.rs:113` |
| — | `struct` | `FrameSet` | `animation.rs:145` |
| — | `struct` | `LayerFrameState` | `animation.rs:158` |
| — | `struct` | `LayerFrameStates` | `animation.rs:168` |

### `duotone` (10 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `ALTERNATE_DUOTONE_COLORS` | `duotone.rs:12` |
| — | `const` | `BLOCK_LEN` | `duotone.rs:10` |
| — | `const` | `NO_COLOR` | `duotone.rs:16` |
| — | `enum` | `InkCount` | `duotone.rs:21` |
| — | `fn` | `alternate_color` | `duotone.rs:94` |
| — | `fn` | `color_at` | `duotone.rs:49` |
| — | `fn` | `write_block` | `duotone.rs:103` |
| — | `struct` | `DuotoneView` | `duotone.rs:56` |
| — | `struct` | `InkRecord` | `duotone.rs:34` |
| — | `type` | `ColorRecord` | `duotone.rs:14` |

### `testgen` (10 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MODES` | `testgen.rs:82` |
| — | `fn` | `all_cases` | `testgen.rs:383` |
| — | `fn` | `layered` | `testgen.rs:253` |
| — | `fn` | `merged_only` | `testgen.rs:117` |
| — | `fn` | `mode_channels` | `testgen.rs:64` |
| — | `fn` | `mode_depths` | `testgen.rs:72` |
| — | `fn` | `pattern_plane` | `testgen.rs:29` |
| — | `fn` | `sample_descriptor` | `testgen.rs:208` |
| — | `fn` | `small` | `testgen.rs:339` |
| — | `struct` | `Case` | `testgen.rs:21` |

### `aco` (9 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_NAME_UNITS` | `aco.rs:22` |
| — | `const` | `MAX_SWATCHES` | `aco.rs:20` |
| — | `enum` | `AcoColor` | `aco.rs:40` |
| — | `fn` | `parse` | `aco.rs:150` |
| — | `fn` | `sections_len` | `aco.rs:172` |
| — | `fn` | `write` | `aco.rs:201` |
| — | `mod` | `space` | `aco.rs:25` |
| — | `struct` | `AcoFile` | `aco.rs:105` |
| — | `struct` | `AcoSwatch` | `aco.rs:96` |

### `engine_data` (9 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `enum` | `Value` | `engine_data.rs:17` |
| — | `fn` | `first_style` | `engine_data.rs:478` |
| — | `fn` | `minimal` | `engine_data.rs:517` |
| — | `fn` | `parse` | `engine_data.rs:287` |
| — | `fn` | `parse_lossy` | `engine_data.rs:297` |
| — | `fn` | `write` | `engine_data.rs:303` |
| — | `fn` | `write_bare` | `engine_data.rs:312` |
| — | `struct` | `ParseError` | `engine_data.rs:117` |
| — | `struct` | `TextStyle` | `engine_data.rs:450` |

### `merged` (9 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `fn` | `declared_dimensions` | `merged.rs:9` |
| — | `fn` | `unpackbits` | `merged.rs:249` |
| — | `pub-use` | `ChannelRows` | `merged.rs:5` |
| — | `pub-use` | `EncodedRow` | `merged.rs:5` |
| — | `pub-use` | `EncodedRows` | `merged.rs:5` |
| — | `struct` | `ChannelRows` | `merged/rows.rs:19` |
| — | `struct` | `EncodedRow` | `merged/rows.rs:28` |
| — | `struct` | `EncodedRows` | `merged/rows.rs:9` |
| — | `struct` | `Merged` | `merged.rs:16` |

### `pixels` (9 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `fn` | `f32_to_bytes` | `pixels.rs:30` |
| — | `fn` | `plane_to_u8` | `pixels.rs:63` |
| — | `fn` | `samples_f32` | `pixels.rs:20` |
| — | `fn` | `samples_u16` | `pixels.rs:15` |
| — | `fn` | `u16_to_bytes` | `pixels.rs:25` |
| — | `fn` | `unpack_bits` | `pixels.rs:44` |
| — | `struct` | `GrayImage` | `pixels.rs:107` |
| — | `struct` | `Layer` | `pixels.rs:240` |
| — | `struct` | `RgbaImage` | `pixels.rs:92` |

### `guides` (8 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `GUIDES_V2` | `guides.rs:51` |
| — | `const` | `GUIDE_IDS` | `guides.rs:53` |
| — | `fn` | `header_v1` | `guides.rs:28` |
| — | `fn` | `ids_count` | `guides.rs:89` |
| — | `fn` | `parse_v1_prefix` | `guides.rs:39` |
| — | `fn` | `parse_v2` | `guides.rs:74` |
| — | `struct` | `GuideV1` | `guides.rs:12` |
| — | `struct` | `GuideV2` | `guides.rs:57` |

### `adjust` (7 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `enum` | `Adjustment` | `adjust.rs:72` |
| — | `fn` | `brightness_contrast_block` | `adjust.rs:18` |
| — | `fn` | `effects` | `adjust.rs:197` |
| — | `fn` | `exposure_block` | `adjust.rs:31` |
| — | `fn` | `hue_saturation_block` | `adjust.rs:44` |
| — | `fn` | `levels_block` | `adjust.rs:57` |
| — | `fn` | `solid_color` | `adjust.rs:190` |

### `grd` (7 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_GRADIENTS` | `grd.rs:14` |
| — | `const` | `MAX_STOPS` | `grd.rs:16` |
| — | `enum` | `GrdColor` | `grd.rs:20` |
| — | `fn` | `parse` | `grd.rs:161` |
| — | `fn` | `write` | `grd.rs:188` |
| — | `struct` | `GrdGradient` | `grd.rs:50` |
| — | `struct` | `GrdStop` | `grd.rs:39` |

### `shc` (7 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_CONTOURS` | `shc.rs:21` |
| — | `const` | `MAX_NAME_UNITS` | `shc.rs:25` |
| — | `const` | `MAX_POINTS` | `shc.rs:23` |
| — | `fn` | `parse` | `shc.rs:74` |
| — | `fn` | `write` | `shc.rs:123` |
| — | `struct` | `ShcContour` | `shc.rs:41` |
| — | `struct` | `ShcPoint` | `shc.rs:30` |

### `act` (6 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `COLOR_COUNT` | `act.rs:13` |
| — | `const` | `PALETTE_LEN` | `act.rs:15` |
| — | `const` | `TRAILER_LEN` | `act.rs:17` |
| — | `fn` | `parse` | `act.rs:46` |
| — | `fn` | `write` | `act.rs:63` |
| — | `struct` | `ActFile` | `act.rs:21` |

### `annotations` (6 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `fn` | `read` | `annotations.rs:130` |
| — | `fn` | `write` | `annotations.rs:209` |
| — | `fn` | `write_text` | `annotations.rs:180` |
| — | `struct` | `Limits` | `annotations.rs:12` |
| — | `struct` | `Record` | `annotations.rs:62` |
| — | `struct` | `Text` | `annotations.rs:98` |

### `csh` (6 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_FILE_BYTES` | `csh.rs:12` |
| — | `const` | `MAX_NAME_UNITS` | `csh.rs:18` |
| — | `const` | `MAX_RECORDS` | `csh.rs:16` |
| — | `const` | `MAX_SHAPES` | `csh.rs:14` |
| — | `fn` | `parse` | `csh.rs:35` |
| — | `struct` | `CshShape` | `csh.rs:22` |

### `header` (6 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_CHANNELS` | `header.rs:9` |
| — | `const` | `MAX_DIMENSION` | `header.rs:7` |
| — | `enum` | `ColorMode` | `header.rs:45` |
| — | `enum` | `Version` | `header.rs:14` |
| — | `fn` | `row_bytes` | `header.rs:188` |
| — | `struct` | `Header` | `header.rs:109` |

### `metadata` (6 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `fn` | `layer_xmp` | `metadata.rs:111` |
| — | `fn` | `parse_shmd` | `metadata.rs:52` |
| — | `fn` | `put_layer_xmp` | `metadata.rs:143` |
| — | `fn` | `take_layer_xmp` | `metadata.rs:122` |
| — | `fn` | `write_shmd` | `metadata.rs:73` |
| — | `struct` | `MetadataItem` | `metadata.rs:16` |

### `tbr` (6 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_BYTES` | `tbr.rs:18` |
| — | `enum` | `Shortcut` | `tbr.rs:25` |
| — | `fn` | `read` | `tbr.rs:153` |
| — | `fn` | `write` | `tbr.rs:99` |
| — | `struct` | `Tool` | `tbr.rs:36` |
| — | `struct` | `ToolbarPreset` | `tbr.rs:46` |

### `asl` (5 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_STYLES` | `asl.rs:28` |
| — | `fn` | `parse` | `asl.rs:89` |
| — | `fn` | `write` | `asl.rs:126` |
| — | `struct` | `AslFile` | `asl.rs:43` |
| — | `struct` | `AslStyle` | `asl.rs:32` |

### `builder` (5 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `enum` | `PixelData` | `builder.rs:21` |
| — | `struct` | `GroupSpec` | `builder.rs:199` |
| — | `struct` | `LayerSpec` | `builder.rs:146` |
| — | `struct` | `MaskSpec` | `builder.rs:133` |
| — | `struct` | `PsdBuilder` | `builder.rs:254` |

### `channel_resources` (5 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `fn` | `alternate_spot_colors` | `channel_resources.rs:63` |
| — | `fn` | `display_info` | `channel_resources.rs:40` |
| — | `fn` | `pascal_names` | `channel_resources.rs:75` |
| — | `struct` | `AlternateSpotColor` | `channel_resources.rs:50` |
| — | `struct` | `DisplayInfo` | `channel_resources.rs:11` |

### `displace_map` (5 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `MAX_MAP_PIXELS` | `displace_map.rs:8` |
| — | `fn` | `parse_map` | `displace_map.rs:25` |
| — | `fn` | `write_map` | `displace_map.rs:42` |
| — | `fn` | `write_map_iter` | `displace_map.rs:49` |
| — | `struct` | `EmbeddedMap` | `displace_map.rs:12` |

### `float` (5 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `DECODE_BUDGET` | `float.rs:26` |
| — | `const` | `MAX_DECODE_PIXELS` | `float.rs:23` |
| — | `fn` | `lab_to_srgb` | `float.rs:107` |
| — | `fn` | `srgb_encode` | `float.rs:101` |
| — | `struct` | `FloatImage` | `float.rs:37` |

### `hdr` (5 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `EXTRA_KEY` | `hdr.rs:19` |
| — | `const` | `TONING_KEY` | `hdr.rs:17` |
| — | `fn` | `color_mode_data_for_depth` | `hdr.rs:72` |
| — | `fn` | `default_toning_data` | `hdr.rs:29` |
| — | `fn` | `is_toning_data` | `hdr.rs:22` |

### `source` (4 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `struct` | `FileSource` | `source.rs:84` |
| — | `struct` | `Source` | `source.rs:158` |
| — | `struct` | `Stored` | `source.rs:207` |
| — | `trait` | `ReadAt` | `source.rs:20` |

### `file` (3 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `enum` | `LayerInfoPlacement` | `file.rs:20` |
| — | `struct` | `GlobalLayerMask` | `file.rs:41` |
| ✓ | `struct` | `PsdFile` | `file.rs:83` |

### `filter_effects` (3 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `struct` | `EffectsPlane` | `filter_effects.rs:35` |
| — | `struct` | `FilterEffects` | `filter_effects.rs:98` |
| — | `struct` | `FilterEffectsItem` | `filter_effects.rs:69` |

### `flat` (3 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `enum` | `Samples` | `flat.rs:6` |
| — | `fn` | `write` | `flat.rs:29` |
| — | `struct` | `Metadata` | `flat.rs:15` |

### `head` (3 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `fn` | `sniff` | `head.rs:128` |
| — | `struct` | `Head` | `head.rs:69` |
| — | `struct` | `HeadView` | `head.rs:27` |

### `slices` (3 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `const` | `SLICES` | `slices.rs:20` |
| — | `struct` | `SliceRecord` | `slices.rs:25` |
| — | `struct` | `SlicesResource` | `slices.rs:65` |

### `error` (2 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `enum` | `PsdError` | `error.rs:11` |
| — | `type` | `Result` | `error.rs:76` |

### `unicode_names` (2 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `fn` | `records` | `unicode_names.rs:12` |
| — | `fn` | `write` | `unicode_names.rs:28` |

### `blend` (1 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| ✓ | `enum` | `BlendMode` | `blend.rs:7` |

### `image_data` (1 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `struct` | `ImageData` | `image_data.rs:19` |

### `preview` (1 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `struct` | `Preview` | `preview.rs:17` |

### `rows` (1 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| — | `struct` | `RowDecoder` | `rows.rs:67` |

### `tree` (1 items)

| Status | Kind | Name | Location |
|---|---|---|---|
| ✓ | `enum` | `LayerNode` | `tree.rs:13` |
