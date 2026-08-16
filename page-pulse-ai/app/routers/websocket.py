from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.websocket_manager import ws_manager

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/scans/{scan_id}")
async def scan_progress_socket(websocket: WebSocket, scan_id: str):
    """
    Client usage:
        const ws = new WebSocket(`ws://host/ws/scans/${scanId}`);
        ws.onmessage = (e) => console.log(JSON.parse(e.data));
        // -> {"status": "running", "progress": 40, "current_url": "..."}
        // -> {"status": "completed", "progress": 100, "overall_score": 82.5}
    """
    await ws_manager.connect(scan_id, websocket)
    try:
        while True:
            await websocket.receive_text()  # keep connection alive; we only push
    except WebSocketDisconnect:
        ws_manager.disconnect(scan_id, websocket)
