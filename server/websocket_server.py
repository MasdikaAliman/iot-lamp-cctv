import asyncio
import json
import websockets
from websockets.server import WebSocketServerProtocol

from config import WS_HOST, WS_PORT, ARDUINO_DEVICES, CLIENT_IPS
from logger import setup_logger
from device.serial_device import SerialDevice

log = setup_logger("ws_server")


class WebSocketServer:
    def __init__(self):
        self.arduino = SerialDevice(ARDUINO_DEVICES[0])

        self._clients: set[WebSocketServerProtocol] = set()

        self.state = {
            "lantai_6": "0",
            "lantai_7": "0",
        }

        self._state_lock = asyncio.Lock()

    async def start(self):
        await self.arduino.start()

        asyncio.create_task(self._serial_reader())

        log.info(f"WS running on ws://{WS_HOST}:{WS_PORT}")

        async with websockets.serve(self._handle_client, WS_HOST, WS_PORT):
            await asyncio.Future()

    async def _handle_client(self, ws: WebSocketServerProtocol):
        self._clients.add(ws)
        client_ip = ws.remote_address[0]
        log.info(f"Client connected: {client_ip} ({len(self._clients)} total)")

        try:
            # Send current state on connect
            await ws.send(json.dumps({
                "type": "state",
                "data": self.state
            }))

            async for message in ws:
                log.info(f"[RECV] {client_ip} → {message}")
                data = self._parse(message)

                if not data or not isinstance(data, dict):
                    log.warning(f"[RECV] {client_ip} sent invalid payload")
                    await ws.send(json.dumps({"status": "error", "msg": "invalid payload"}))
                    continue

                if client_ip in CLIENT_IPS:
                    source = CLIENT_IPS[client_ip]
                else:
                    source = data.get("source")

                state = data.get("state")

                if source is None or state is None:
                    await ws.send(json.dumps({"status": "error", "msg": "missing source or state"}))
                    continue

              
                if source not in self.state:
                    await ws.send(json.dumps({
                        "status": "error",
                        "msg": f"unknown source: {source}"
                    }))
                    continue

                log.info(f"[CMD] {client_ip} → {source} = {state}")

                async with self._state_lock:
                    self.state[source] = state
                    cmd = SerialDevice.build_full_command(self.state)

                log.info(f"[SERIAL] Sending to Arduino: {cmd}")
                success = await self.arduino.send_command(cmd)

                if success:
                    await ws.send(json.dumps({
                        "status": "ok",
                        "sent": cmd,
                        "state": self.state,
                    }))
              
                    await self._broadcast({
                        "type": "state",
                        "data": self.state
                    }, exclude=ws)
                else:
                    await ws.send(json.dumps({
                        "status": "error",
                        "msg": "serial disconnected"
                    }))

        except websockets.exceptions.ConnectionClosed:
            log.info("Client disconnected")
        finally:
            self._clients.discard(ws)

    def _parse(self, raw: str):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    async def _serial_reader(self):
        while True:
            line = await self.arduino.read_line()

            if line:
                log.info(f"[SERIAL] {line}")
                await self._broadcast({
                    "type": "serial",
                    "data": line
                })

            await asyncio.sleep(0.1)

    async def _broadcast(self, msg: dict, exclude: WebSocketServerProtocol | None = None):
        if not self._clients:
            return

        dead = []

        for ws in self._clients:
            if ws is exclude:
                continue
            try:
                await ws.send(json.dumps(msg))
            except Exception:
                dead.append(ws)

        for ws in dead:
            self._clients.discard(ws)


async def main():
    server = WebSocketServer()
    await server.start()


if __name__ == "__main__":
    asyncio.run(main())