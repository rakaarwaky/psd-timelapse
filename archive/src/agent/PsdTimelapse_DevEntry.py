"""
Module: PsdTimelapse_DevEntry.py

Tujuan:
    Entry point aplikasi untuk lingkungan Development/CLI.

Masalah:
    Dibutuhkan cara cepat untuk menjalankan dan menguji pipeline PSD-to-Video secara manual di terminal lokal.

Solusi:
    Menyediakan skrip utama yang menginisialisasi aplikasi dalam mode development dan menjalankan skenario pengujian.
"""

import asyncio
import os
import sys

# Ensure src is in python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))

from src.bootstrap._00_foundation.app_orchestrator import app_orchestrator
from src.infrastructure._01_platform._01_config.Config_Loader import config


async def main():
    print("🚀 PSD Performance Engine - Agency Model Demo\n")

    try:
        # Start the App
        agency = await app_orchestrator.startup()

        # Demo: Accessing capabilities through Agency
        print("\n🔍 Verifying Agency Capabilities:")

        scripting = agency.get_capability("scripting")
        animator = agency.get_capability("animator")
        compositor = agency.get_capability("compositor")
        render = agency.get_capability("rendering")
        system = agency.get_capability("system")

        agents = {
            "Scripting": scripting,
            "Animator": animator,
            "Compositor": compositor,
            "Render": render,
            "System": system,
        }

        for name, agent in agents.items():
            status = "✅ ONLINE" if agent else "❌ OFFLINE"
            print(f"   - {name} Agent: {status}")

        print("\n💡 Demo: Running a simple script via Agency...")
        if scripting:
            result = scripting.execute_script(
                "analyze_and_plan", {"source": "demo_timeline", "strategy": "simple"}
            )
            if result.is_success:
                print(f"   ✅ Script Result: {result.unwrap().id}")

        print("\n💡 Demo: System Health Check...")
        if system:
            health = system.get_system_health()
            print(
                f"   📊 CPU: {health.get('cpu_percent')}% | Memory: {health.get('memory_percent')}%"
            )

    except Exception as e:
        print(f"\n❌ Application failed to start: {e}")
        import traceback

        traceback.print_exc()
    finally:
        # Shutdown
        await app_orchestrator.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
