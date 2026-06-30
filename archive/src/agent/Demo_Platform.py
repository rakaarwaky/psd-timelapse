"""
Module: Demo_Platform.py

Tujuan:
    Skrip demonstrasi untuk modul Platform.

Masalah:
    Dibutuhkan contoh penggunaan praktis untuk memverifikasi fungsionalitas infrastruktur secara terisolasi.

Solusi:
    Menyediakan kode contoh yang menjalankan fitur utama modul tersebut dalam lingkungan mandiri.
"""

import asyncio
import os
import sys

# Ensure src is in python path
sys.path.append(
    os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../"))
)

# Import Platform Modules
from src.infrastructure._01_platform._01_config.Config_Loader import config
from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    LogEvent,
    logger,
)
from src.infrastructure._01_platform._02_observability.Service_Telemetry import (
    telemetry,
)
from src.infrastructure._01_platform._04_sanitation.Orphan_Scanner import (
    run_orphan_scan,
)
from src.infrastructure._01_platform._03_integrity.Promoter_Code import (
    PromotionRequest,
    promoter,
)


class PlatformEngineeringBootstrap:
    async def initialize(self):
        print("🚀 Initializing Platform Engineering Stack...\n")

        # 1. Load Configuration
        print("1. 📁 Loading configuration...")
        env = config.get("NODE_ENV")
        port = config.get("PORT")
        print(f"   Environment: {env}")
        print(f"   Port: {port}\n")

        # 2. Initialize Logger
        print("2. 📝 Initializing structured logger...")
        logger.info(
            "Platform engineering stack initializing",
            extra={"event": LogEvent.SYSTEM_STARTUP, "version": "1.0.0"},
        )
        print("   ✅ Logger ready\n")

        # 3. Initialize Telemetry
        print("3. 📊 Initializing telemetry...")
        telemetry.initialize("platform-engineering")
        metrics = telemetry.create_business_metrics()
        print("   ✅ Telemetry ready\n")

        # 4. Run Orphan Detection
        print("4. 🧹 Checking for orphan code...")
        orphans = await run_orphan_scan()
        if orphans:
            logger.warning(
                f"Found {len(orphans)} orphan files",
                extra={"event": LogEvent.SYSTEM_ERROR, "orphanCount": len(orphans)},
            )
        print("   ✅ Orphan detection completed\n")

        # 5. Demo Promotion
        print("5. 🔒 Testing promotion system...")
        demo_request = PromotionRequest(
            files=["src/bootstrap/3a-dev/main_platform_demo.py"],
            from_environment="development",
            to_environment="staging",
            requester="demo-user",
            reason="Initial deployment",
            semantic_uids=["platform:bootstrap:v1.0"],
        )

        result = await promoter.validate_promotion(demo_request)
        print(
            f"   Promotion validation: {'✅ PASS' if result.is_valid else '❌ FAIL'}\n"
        )

        # 6. Record startup metrics
        metrics["record_request_duration"](100, "/startup", "GET")
        metrics["record_transaction"](1, "USD")

        print("🎉 Platform Engineering Stack Initialized Successfully!")
        print("=" * 50)
        print("📁 Config Loader: Ready")
        print("📝 Structured Logger: Ready")
        print("📊 OpenTelemetry: Ready")
        print("🧹 Orphan Detector: Ready")
        print("🔒 Code Promoter: Ready")
        print("=" * 50 + "\n")

        self.simulate_application()

    def simulate_application(self):
        # Simulasi log
        logger.log_auth_login("u_123", "SUCCESS", "192.168.1.1")

        # Simulasi runtime config update
        try:
            print("\n🔄 Changing log level to DEBUG at runtime...")
            config.update("LOG_LEVEL", "DEBUG")
            logger.debug(LogEvent.SYSTEM_DEBUG, "Log level changed to DEBUG")
        except Exception as e:
            print(f"Failed to update config: {e}")

    async def shutdown(self):
        print("\n🛑 Shutting down Platform Engineering Stack...")
        telemetry.shutdown()
        logger.info(
            LogEvent.SYSTEM_SHUTDOWN, "Platform engineering stack shutting down"
        )
        print("👋 Goodbye!")


if __name__ == "__main__":
    bootstrap = PlatformEngineeringBootstrap()
    try:
        asyncio.run(bootstrap.initialize())
    except KeyboardInterrupt:
        asyncio.run(bootstrap.shutdown())
