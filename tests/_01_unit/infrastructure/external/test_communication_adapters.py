"""
Tujuan:
    Provide unit tests for pure external communication adapters.
Masalah:
    Basic IO adapters need verification without running full end-to-end integration.
Solusi:
    Implement fast unit tests verifying standard library wrappers (logger, time, random).
"""

from unittest.mock import MagicMock, patch

import pytest

from src.bootstrap._03_testing.test_domain_bridge import (
    AdapterStdLogger,
    Adapter_SystemRandom,
    AdapterSystemTime,
)


class TestAdapterStdLogger:
    @pytest.fixture
    def logger_adapter(self):
        # Prevent actually configuring root loggers aggressively during tests
        with patch("logging.getLogger") as mock_get:
            mock_logger = MagicMock()
            mock_logger.handlers = []
            mock_get.return_value = mock_logger

            adapter = AdapterStdLogger(name="TestLogger")
            return adapter, mock_logger

    def test_logging_levels(self, logger_adapter):
        adapter, mock_logger = logger_adapter

        adapter.debug("debug message", key="val")
        mock_logger.debug.assert_called_with("debug message | {'key': 'val'}")

        adapter.info("info msg")
        mock_logger.info.assert_called_with("info msg")

        adapter.warning("warn msg")
        mock_logger.warning.assert_called_with("warn msg")

        exc = ValueError("err")
        adapter.error("err msg", exception=exc)
        mock_logger.error.assert_called_with("err msg", exc_info=exc)

        adapter.trace("trace msg")
        mock_logger.debug.assert_called_with("[TRACE] trace msg")

    def test_metadata(self, logger_adapter):
        adapter, _ = logger_adapter
        info = adapter.get_adapter_info()
        assert info.name == "Standard Logger"
        assert adapter.health_check() is True


class TestAdapterSystemTime:
    def test_time_methods(self):
        adapter = AdapterSystemTime()
        assert adapter.now() > 0
        assert adapter.now_ms() > 0

        start = adapter.now()
        adapter.sleep(0.01)
        elapsed = adapter.elapsed_since(start)
        assert elapsed > 0

    def test_metadata(self):
        adapter = AdapterSystemTime()
        info = adapter.get_adapter_info()
        assert info.name == "System Time Adapter"
        assert adapter.health_check() is True


class TestAdapterSystemRandom:
    def test_random_methods(self):
        adapter = Adapter_SystemRandom(seed=42)

        # Test choice
        items = ["a", "b", "c"]
        choice = adapter.choice(items)
        assert choice in items

        # Test uniform
        val = adapter.uniform(1.0, 5.0)
        assert 1.0 <= val <= 5.0

        # Test randint
        val_int = adapter.randint(10, 20)
        assert 10 <= val_int <= 20

        # Test shuffle
        seq = [1, 2, 3, 4, 5]
        adapter.shuffle(seq)
        assert set(seq) == {1, 2, 3, 4, 5}

        # Test set_seed
        adapter.set_seed(123)
        val1 = adapter.randint(0, 100)
        adapter.set_seed(123)
        val2 = adapter.randint(0, 100)
        assert val1 == val2
