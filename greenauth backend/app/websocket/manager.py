from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._channels: dict[str, list[WebSocket]] = {}

    async def connect(self, channel: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._channels.setdefault(channel, []).append(websocket)

    def disconnect(self, channel: str, websocket: WebSocket) -> None:
        clients = self._channels.get(channel)
        if not clients:
            return
        if websocket in clients:
            clients.remove(websocket)
        if not clients:
            self._channels.pop(channel, None)

    async def broadcast(self, channel: str, message: str) -> None:
        clients = list(self._channels.get(channel, []))
        for connection in clients:
            await connection.send_text(message)


manager = ConnectionManager()
