from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.auth.supabase_jwt import verify_supabase_access_token
from app.websocket.manager import manager

router = APIRouter()


@router.websocket("/ws/{channel}")
async def websocket_endpoint(
    websocket: WebSocket,
    channel: str,
    token: str | None = Query(default=None),
) -> None:
    if not token:
        await websocket.close(code=1008)
        return
    payload = verify_supabase_access_token(token)
    if payload is None:
        await websocket.close(code=1008)
        return
    await manager.connect(channel, websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.broadcast(channel, data)
    except WebSocketDisconnect:
        manager.disconnect(channel, websocket)
