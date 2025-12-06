# server.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import uvicorn
import json
from typing import Dict, List

app = FastAPI()
# Serve static client file from ./static
app.mount("/static", StaticFiles(directory="static"), name="static")

# rooms: room_id -> list of websocket connections
rooms: Dict[str, List[WebSocket]] = {}

@app.get("/")
async def index():
    return HTMLResponse("""<html><body>
    <h3>Signalisation WebRTC (FastAPI)</h3>
    <p>Ouvre <a href="/static/client.html" target="_blank">client</a></p>
    </body></html>""")

@app.websocket("/ws/{room_id}/{peer_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: str, peer_id: str):
    """
    WebSocket endpoint for signaling.
    URL: /ws/{room_id}/{peer_id}
    peer_id is any client identifier (string) chosen by client.
    """
    await websocket.accept()
    if room_id not in rooms:
        rooms[room_id] = []
    rooms[room_id].append(websocket)
    try:
        while True:
            message = await websocket.receive_text()
            # forward message to other peers in same room
            data = json.loads(message)
            # attach sender id if not present
            data.setdefault("from", peer_id)
            text = json.dumps(data)
            # Broadcast to all other participants
            for conn in rooms.get(room_id, []):
                if conn is websocket:
                    continue
                try:
                    await conn.send_text(text)
                except Exception:
                    pass
    except WebSocketDisconnect:
        # remove connection
        if room_id in rooms and websocket in rooms[room_id]:
            rooms[room_id].remove(websocket)
        # cleanup empty room
        if room_id in rooms and not rooms[room_id]:
            del rooms[room_id]
    except Exception as e:
        # best-effort cleanup
        if room_id in rooms and websocket in rooms[room_id]:
            rooms[room_id].remove(websocket)
        if room_id in rooms and not rooms[room_id]:
            del rooms[room_id]

if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)