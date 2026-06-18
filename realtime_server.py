import asyncio
import websockets
import json

async def handler(websocket):
    async for message in websocket:
        data = json.loads(message)
        uv = data.get("uv", [])
        response = {"message": "Received UV data", "count": len(uv)}
        await websocket.send(json.dumps(response))

async def start_server():
    async with websockets.serve(handler, "localhost", 8765):
        print("Realtime server running on ws://localhost:8765")
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(start_server())

