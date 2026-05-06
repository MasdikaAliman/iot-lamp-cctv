# server/config.py
"""Central config. Override via environment variables for deployment."""

import os

# WebSocket
WS_HOST = os.getenv("WS_HOST", "0.0.0.0")
WS_PORT = int(os.getenv("WS_PORT", 8765))

# Serial / Arduino
SERIAL_BAUD = int(os.getenv("SERIAL_BAUD", 115200))
SERIAL_TIMEOUT = float(os.getenv("SERIAL_TIMEOUT", 1.0))
SERIAL_RECONNECT_DELAY = float(os.getenv("SERIAL_RECONNECT_DELAY", 3.0))

# Arduino USB identifiers
ARDUINO_DEVICES = [
    {
        "id": "arduino_main",
        "vid": 0x1A86,
        "pid": 0x7523,
        "description": "Main lamp controller",
    },
]

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE  = os.getenv("LOG_FILE", "server.log")

# Client IP to Source mapping
CLIENT_IPS = {
    "192.168.1.10": "lantai_6",  # CCTV Floor 6 IP
    "192.168.1.20": "lantai_7",  # CCTV Floor 7 IP
}