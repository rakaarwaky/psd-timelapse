"""Benchmark CapabilitiesLayerClassifier across its classification branches."""

from modules.scripting.src.capabilities_layer_classifier import (
    CapabilitiesLayerClassifier,
)


def test_bench_classify_single(benchmark, classify_layers):
    """Classify one layer from a representative batch."""
    layer = classify_layers[0]
    benchmark(CapabilitiesLayerClassifier.classify_layer, layer)


def test_bench_classify_batch(benchmark, classify_layers):
    """Classify every layer in a representative batch (per-layer cost)."""
    benchmark(
        lambda: [
            CapabilitiesLayerClassifier.classify_layer(layer)
            for layer in classify_layers
        ]
    )


def test_bench_resolve_source_direction(benchmark, classify_layers):
    """Resolve a fallback source direction for one layer."""
    layer = classify_layers[0]
    benchmark(
        CapabilitiesLayerClassifier.resolve_source_direction, layer, "vertical", None
    )
