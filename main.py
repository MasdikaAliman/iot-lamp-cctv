"""IoT Lamp & CCTV — WebSocket Server Entry Point."""

import asyncio
from server.websocket_server import WebSocketServer


async def main():
    server = WebSocketServer()
    await server.start()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nServer stopped.")
