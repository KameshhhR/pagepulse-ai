"""
ADVANCED FEATURE: Real-time scan progress over WebSockets.

Instead of the client polling GET /scans/{id}/status every second, they
open a WebSocket to /ws/scans/{id} and receive push updates as the
orchestrator progresses through pages. This is a standard pattern for any
long-running-job UI (think GitHub Actions log streaming, CI dashboards).

For a single-process deployment, an in-memory dict of connections is
enough. For a multi-process deployment (multiple API replicas behind a
load balancer), replace the broadcast with Redis Pub/Sub so any replica
can publish and any replica holding the client's socket can relay it --
the public `.broadcast()` interface would stay identical.
"""
import json

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, scan_id: str, websocket: WebSocket):
        await websocket.accept()
        self._connections.setdefault(scan_id, []).append(websocket)

    def disconnect(self, scan_id: str, websocket: WebSocket):
        if scan_id in self._connections:
            self._connections[scan_id] = [
                ws for ws in self._connections[scan_id] if ws is not websocket
            ]
            if not self._connections[scan_id]:
                del self._connections[scan_id]

    async def broadcast(self, scan_id: str, message: dict):
        for ws in self._connections.get(scan_id, []):
            try:
                await ws.send_text(json.dumps(message))
            except Exception:
                pass  # connection likely closed; cleaned up on next disconnect


ws_manager = ConnectionManager()

# --- Production upgrade path (Redis Pub/Sub, documented not implemented) ---
# async def broadcast(self, scan_id: str, message: dict):
#     await self.redis.publish(f"scan:{scan_id}", json.dumps(message))
# (each API replica subscribes to the channels for scans it has sockets open for)
