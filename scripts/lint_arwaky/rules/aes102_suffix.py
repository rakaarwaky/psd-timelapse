from lint_arwaky.rules.aes101_naming import make


STRICT_SUFFIXES = {
    "root": {"_entry", "_container"},
    "taxonomy": {"_vo", "_entity", "_error", "_event", "_constant", "_utility", "_helper"},
    "contract": {"_port", "_protocol", "_aggregate"},
    "agent": {"_orchestrator"},
    "surfaces": {"_command", "_controller", "_page", "_view", "_component", "_router", "_layout", "_hook", "_store", "_action", "_screen"},
}

FLEXIBLE_FORBIDDEN_SUFFIXES = {"capabilities", "infrastructure"}

FORBIDDEN_FOR_FLEXIBLE = {
    "_vo", "_entity", "_error", "_event", "_constant", "_constants",
    "_utility", "_helper", "_port", "_protocol", "_aggregate",
}

ALLOWED_FOR_FLEXIBLE = {
    "capabilities": {
        "_checker", "_analyzer", "_processor", "_evaluator", "_resolver",
        "_validator", "_formatter", "_executor", "_transformer", "_calculator",
        "_builder", "_compiler", "_aggregator", "_classifier", "_extractor",
        "_reporter", "_mapper", "_filter", "_collector", "_comparator",
        "_scorer", "_inspector", "_reviewer", "_assessor", "_auditor",
    },
    "infrastructure": {
        "_adapter", "_provider", "_scanner", "_client", "_schemas",
        "_lifespan", "_wrapper", "_tracer", "_tracker", "_variants",
        "_detector", "_patterns", "_system", "_repository", "_cache",
        "_loader", "_writer", "_reader", "_driver", "_connector",
        "_gateway", "_serializer", "_encoder", "_decoder", "_fetcher",
        "_watcher", "_indexer", "_dispatcher", "_recorder", "_proxy",
        "_publisher", "_subscriber", "_listener", "_poller", "_streamer",
    },
}

_SUFFIX_CANDIDATES = sorted(
    [
        "entry", "container", "vo", "entity", "error", "event", "constant",
        "utility", "helper", "port", "protocol", "aggregate", "orchestrator",
        "command", "controller", "page", "view", "component", "router",
        "layout", "hook", "store", "action", "screen", "checker", "analyzer",
        "processor", "evaluator", "resolver", "validator", "formatter",
        "executor", "transformer", "calculator", "builder", "compiler",
        "aggregator", "classifier", "extractor", "reporter", "mapper",
        "filter", "collector", "comparator", "scorer", "inspector",
        "reviewer", "assessor", "auditor", "adapter", "provider", "scanner",
        "client", "schemas", "lifespan", "wrapper", "tracer", "tracker",
        "variants", "detector", "patterns", "system", "repository", "cache",
        "loader", "writer", "reader", "driver", "connector", "gateway",
        "serializer", "encoder", "decoder", "fetcher", "watcher", "indexer",
        "dispatcher", "recorder", "proxy", "publisher", "subscriber",
        "listener", "poller", "streamer",
    ],
    key=len,
    reverse=True,
)


def check_aes102(filename: str, layer: str) -> list[dict]:
    if "." not in filename:
        return []
    stem = filename.split(".")[0]
    suffix = None
    for part in _SUFFIX_CANDIDATES:
        candidate = f"_{part}"
        if stem.endswith(candidate):
            suffix = candidate
            break

    if layer in STRICT_SUFFIXES:
        if suffix not in STRICT_SUFFIXES[layer]:
            return [make("AES102", filename, 1, f"Strict suffix rule violated for layer `{layer}`")]
        return []

    if layer in FLEXIBLE_FORBIDDEN_SUFFIXES:
        if suffix in FORBIDDEN_FOR_FLEXIBLE:
            return [make("AES102", filename, 1, f"Forbidden suffix `{suffix}` for layer `{layer}`")]
        allowed = ALLOWED_FOR_FLEXIBLE.get(layer, set())
        if allowed and suffix not in allowed:
            return [make("AES102", filename, 1, f"Suffix `{suffix}` not allowed for layer `{layer}`")]
        return []

    return []
