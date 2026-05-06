# IoT Lamp & CCTV Controller

An asynchronous, WebSocket-based IoT system for controlling hardware lamps (via Arduino relays) triggered by automated CCTV clients.

## Architecture

This project consists of three main components:

1. **WebSocket Server**: Acts as the central hub. It maintains the global state of all lamps, listens for state change requests from CCTV clients, and forwards combined commands to the hardware controller.
2. **Serial Device Manager**: Automatically discovers and connects to an Arduino via USB Serial. It translates the server's state dictionary into a simple CSV format (e.g., `1,0`) that the Arduino can parse.
3. **Production Client**: A robust, importable Python class (`LampClient`) designed to be embedded in automated CCTV motion-detection scripts.

## Key Features

- **Asynchronous Design**: Built entirely on `asyncio` and `websockets` for non-blocking performance.
- **IP-Based Source Mapping**: The server automatically identifies which floor/camera is sending a command based on the client's IP address. Clients don't need to send complex payloads; they just send `{"state": "1"}`.
- **Auto-Reconnection**: Both the Serial connection to the Arduino and the WebSocket connections from the clients feature automatic background reconnection logic.
- **Centralized Logging**: All components use a unified logging system (`logger.py`) that outputs to both the console and a `server.log` file.

## Setup & Installation

1. **Install Python Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Arduino Setup**:
   - Open `SERIAL_CCTV_LAMP/SERIAL_CCTV_LAMP.ino` in the Arduino IDE.
   - Upload it to your Arduino.
   - Ensure your Arduino is connected via USB. The system will automatically find it based on the Vendor ID (VID) and Product ID (PID) configured in `config.py`.

## Configuration (`config.py`)

All core settings are managed in `config.py` (and can be overridden by environment variables):

- `WS_HOST` / `WS_PORT`: WebSocket server binding address.
- `SERIAL_BAUD`: Must match the Arduino sketch (Default: `115200`).
- `ARDUINO_DEVICES`: A list of acceptable VID/PID combinations for auto-discovery.
- **`CLIENT_IPS`**: Maps specific IP addresses to their corresponding floor/lamp.
  ```python
  CLIENT_IPS = {
      "192.168.1.10": "lantai_6",  # If this IP connects, it controls lantai_6
      "192.168.1.20": "lantai_7",
  }
  ```

## Running the Server

Start the main server process:
```bash
python main.py
```
The server will start listening for WebSocket connections and automatically begin searching for the Arduino.

## Integrating the CCTV Client

The `client.py` module provides a `LampClient` class that you can import directly into your existing CCTV Python scripts (e.g., OpenCV motion detection scripts).

```python
import asyncio
from client import LampClient

async def run_cctv():
    # Initialize and connect the client in the background
    client = LampClient(host="192.168.1.100", port=8765)
    await client.start()
    
    # ... your CCTV logic loop ...
    while True:
        # If your CCTV detects motion:
        if motion_detected():
            # Since the server maps our IP to our floor, we just send state="1"
            await client.send_state(state="1")
        else:
            await client.send_state(state="0")
            
        await asyncio.sleep(0.1)

if __name__ == "__main__":
    asyncio.run(run_cctv())
```

You can also run `python client.py` directly from the terminal to see a demonstration of the background connection and heartbeat.

## Hardware Behavior

The Arduino sketch (`SERIAL_CCTV_LAMP.ino`) expects a comma-separated string ending with a newline.
For example: `1,0\n`
- The first value controls `RELAY1` (Pin 7)
- The second value controls `RELAY2` (Pin 8)

When the server receives a command from a client, it merges it with the global state and dispatches the full string to the Arduino immediately.
