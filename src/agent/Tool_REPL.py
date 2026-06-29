"""
Module: src/bootstrap/_01_development/_02_tools/Tool_REPL.py

Tujuan:
    Komponen pendukung bootstrap layer.

Masalah:
    Logika inisialisasi yang tersegmentasi.

Solusi:
    Mengimplementasikan bagian spesifik dari proses startup atau operasional aplikasi.
"""
import asyncio
import code
import sys
import os

# Adjust path to include src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))

from src.bootstrap._00_foundation import initialize_infrastructure, shutdown_infrastructure

async def main():
    print("\n🚀 Starting PSD Timelapse Development REPL...")
    print("⏳ Initializing Infrastructure...\n")
    
    try:
        infra = await initialize_infrastructure()
        
        # Context for the REPL
        context = {
            "infra": infra,
            "config": infra.config,
            "logger": infra.logger,
            "db": infra.db,
            "bus": infra.event_bus,
            "pubsub": infra.pubsub,
            "storage": infra.storage,
            "scheduler": infra.scheduler,
            "asyncio": asyncio,
        }
        
        print("\n✅ Environment Ready!")
        print("Available variables:")
        print("  - infra: InfrastructureContainer")
        print("  - config: PlatformConfig")
        print("  - logger: Logger_Structured")
        print("  - db: DatabaseManager")
        print("  - bus: EventBus")
        print("  - storage: IStorageProvider")
        print("\nType 'exit()' to quit.\n")
        
        # Run interactive console in a separate thread to not block asyncio loop if needed
        # But standard code.interact blocks. For async REPL proper we'd need aioconsole.
        # For now, simple blocking REPL is enough for inspecting state.
        
        code.interact(local=context, banner="")
        
        # Cleanup after exit
        await shutdown_infrastructure(infra)
        
    except Exception as e:
        print(f"\n❌ Failed to start REPL: {e}")
        sys.exit(1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 REPL closed.")
