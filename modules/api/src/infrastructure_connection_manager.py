"""
Module: src/surfaces/_00_api/services/connection_manager.py

Tujuan:
    Komponen pendukung bootstrap layer.

Masalah:
    Logika inisialisasi yang tersegmentasi.

Solusi:
    Mengimplementasikan bagian spesifik dari proses startup atau operasional aplikasi.
"""

from __future__ import annotations
from datetime import datetime
from typing import Dict, List
from fastapi import WebSocket


class ConnectionManager:
    """Manages WebSocket connections for both developer logs and client status updates."""

    def __init__(self) -> None:
        self.dev_connections: Dict[str, List[WebSocket]] = {}
        self.client_connections: Dict[str, List[WebSocket]] = {}

    async def connect_dev(self, websocket: WebSocket, process_id: str) -> None:
        await websocket.accept()
        if process_id not in self.dev_connections:
            self.dev_connections[process_id] = []
        self.dev_connections[process_id].append(websocket)

    def disconnect_dev(self, websocket: WebSocket, process_id: str) -> None:
        if process_id in self.dev_connections:
            self.dev_connections[process_id].remove(websocket)
            if not self.dev_connections[process_id]:
                del self.dev_connections[process_id]

    async def broadcast_log_to_devs(self, process_id: str, log_message: str) -> None:
        """Broadcast raw log message to connected developers."""
        if process_id in self.dev_connections:
            timestamp = datetime.now().strftime("%H:%M:%S")
            formatted_log = f"[{timestamp}] {log_message}"
            for connection in self.dev_connections[process_id]:
                await connection.send_text(formatted_log)

    async def connect_client(self, websocket: WebSocket, process_id: str) -> None:
        await websocket.accept()
        if process_id not in self.client_connections:
            self.client_connections[process_id] = []
        self.client_connections[process_id].append(websocket)

    def disconnect_client(self, websocket: WebSocket, process_id: str) -> None:
        if process_id in self.client_connections:
            self.client_connections[process_id].remove(websocket)
            if not self.client_connections[process_id]:
                del self.client_connections[process_id]

    async def broadcast_status_to_clients(
        self, process_id: str, status_data: dict
    ) -> None:
        """Broadcast JSON status update to connected clients."""
        if process_id in self.client_connections:
            for connection in self.client_connections[process_id]:
                await connection.send_json(status_data)


manager = ConnectionManager()
