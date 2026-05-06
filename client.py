"""IoT Lamp CCTV — Production WebSocket Client.

Provides a robust LampClient class that can be imported and used
by automated scripts (e.g., CCTV motion detection) to control lamps.
"""

import asyncio
import json
import websockets

from logger import setup_logger

log = setup_logger("ws_client")

class LampClient:
    """Production-ready background client for the IoT Lamp server."""

    def __init__(self, host: str = "localhost", port: int = 8765):
        self.uri = f"ws://{host}:{port}"
        self.ws = None
        self._state: dict = {}
        self._running = False
        self._connected = False
        self._reconnect_delay = 3.0
        self._main_task = None

    async def start(self):
        """Start the client background tasks."""
        if self._running:
            return
        self._running = True
        self._main_task = asyncio.create_task(self._run_loop())
        log.info(f"Client started. Connecting to {self.uri}")

    async def stop(self):
        """Stop the client and close connections."""
        self._running = False
        self._connected = False
        if self._main_task:
            self._main_task.cancel()
            try:
                await self._main_task
            except asyncio.CancelledError:
                pass
        
        if self.ws:
            try:
                await self.ws.close()
            except Exception:
                pass
            log.info("WebSocket connection closed.")

    async def _run_loop(self):
        """Main connection and listener loop with auto-reconnect."""
        while self._running:
            try:
                async with websockets.connect(self.uri) as ws:
                    self.ws = ws
                    self._connected = True
                    log.info("Successfully connected to server.")
                    await self._listener()
            except (ConnectionRefusedError, OSError) as e:
                log.warning(f"Connection failed: {e}. Retrying in {self._reconnect_delay}s...")
            except websockets.exceptions.ConnectionClosed:
                log.warning(f"Connection lost. Retrying in {self._reconnect_delay}s...")
            except Exception as e:
                log.error(f"Unexpected client error: {e}")
            finally:
                self._connected = False
            
            if self._running:
                await asyncio.sleep(self._reconnect_delay)

    async def _listener(self):
        """Listen for state updates or serial responses from the server."""
        try:
            async for raw in self.ws:
                try:
                    data = json.loads(raw)
                    msg_type = data.get("type")

                    if msg_type == "state":
                        self._state = data["data"]
                        log.debug(f"Server state updated: {self._state}")
                    elif msg_type == "serial":
                        log.debug(f"[SERIAL] {data['data']}")
                    elif "status" in data:
                        if data["status"] == "ok":
                            self._state = data.get("state", self._state)
                            log.debug(f"Command OK: {data.get('sent', '')}")
                        else:
                            log.error(f"Command ERROR: {data.get('msg', '')}")
                except json.JSONDecodeError:
                    log.error(f"Received invalid JSON: {raw}")
        except websockets.exceptions.ConnectionClosed:
            raise

    async def send_state(self, state: str, source: str = None) -> bool:
        """
        Send a state change request to the server.
        
        If the server relies on IP mapping (CLIENT_IPS), `source` can be None.
        If `source` is provided, it explicitly targets a floor (e.g., 'lantai_6').
        
        Returns True if the command was sent successfully, False otherwise.
        """
        if not self._connected or not self.ws:
            log.warning("Cannot send state: WebSocket is not connected.")
            return False

        payload = {"state": str(state)}
        if source:
            payload["source"] = source

        try:
            await self.ws.send(json.dumps(payload))
            log.info(f"Sent state request: {payload}")
            return True
        except Exception as e:
            log.error(f"Failed to send state request: {e}")
            return False

    @property
    def is_connected(self) -> bool:
        """Check if the client is currently connected to the server."""
        return self._connected

    @property
    def current_state(self) -> dict:
        """Get the latest known state of the system."""
        return self._state


# ── Demonstration / Usage Example ──────────────────────────────────────────
async def main():
    import argparse
    parser = argparse.ArgumentParser(description="IoT Lamp Production Client Demo")
    parser.add_argument("--host", default="localhost", help="Server host")
    parser.add_argument("--port", type=int, default=8765, help="Server port")
    args = parser.parse_args()

    client = LampClient(host=args.host, port=args.port)
    await client.start()

    try:
        # Keep the script running to demonstrate background connection
        while True:
            await asyncio.sleep(5)
            
            # Example of how a CCTV script might trigger a lamp:
            # if motion_detected():
            await client.send_state(state="1", source="lantai_6")
            await asyncio.sleep(5)
            await client.send_state(state="0", source="lantai_6")
            if client.is_connected:
                log.info(f"Heartbeat - Current server state: {client.current_state}")
    except KeyboardInterrupt:
        log.info("Shutting down client...")
    finally:
        await client.stop()

if __name__ == "__main__":
    asyncio.run(main())
