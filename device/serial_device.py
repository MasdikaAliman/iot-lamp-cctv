import asyncio
import serial
import serial.tools.list_ports
from logger import setup_logger
from config import SERIAL_BAUD, SERIAL_TIMEOUT, SERIAL_RECONNECT_DELAY

log = setup_logger("serial_manager")


def find_port_by_vid_pid(vid: int, pid: int) -> str | None:
    for port in serial.tools.list_ports.comports():
        if port.vid == vid and port.pid == pid:
            log.info(f"Found Arduino on {port.device}")
            return port.device
    return None


class SerialDevice:
    def __init__(self, device_cfg: dict):
        self.device_id = device_cfg["id"]
        self.vid = device_cfg["vid"]
        self.pid = device_cfg["pid"]

        self._serial: serial.Serial | None = None
        self._lock = asyncio.Lock()
        self._connected = False
        self._running = False

    async def start(self):
        self._running = True
        asyncio.create_task(self._reconnect_loop())

    async def stop(self):
        self._running = False
        if self._serial and self._serial.is_open:
            self._serial.close()

    async def _reconnect_loop(self):
        while self._running:
            if not self._connected:
                port = find_port_by_vid_pid(self.vid, self.pid)
                if port:
                    try:
                        self._serial = serial.Serial(
                            port,
                            baudrate=SERIAL_BAUD,
                            timeout=SERIAL_TIMEOUT,
                        )
                        await asyncio.sleep(2.0)
                        self._connected = True
                        log.info(f"[{self.device_id}] Connected on {port}")
                    except serial.SerialException as e:
                        log.warning(f"Connect failed: {e}")
                else:
                    log.warning("Device not found, retrying...")

            await asyncio.sleep(SERIAL_RECONNECT_DELAY)

    async def send_command(self, message: str) -> bool:
        if not self._connected or not self._serial:
            return False

        async with self._lock:
            try:
                msg = message.strip() + "\n"
                log.info(f"Sending to Arduino: {msg}")
                self._serial.write(msg.encode())
                return True
            except Exception:
                self._connected = False
                return False

    async def read_line(self) -> str | None:
        if not self._connected or not self._serial:
            return None

        try:
            line = self._serial.readline().decode(errors="ignore").strip()
            return line if line else None
        except Exception:
            self._connected = False
            return None


    @staticmethod
    def build_full_command(state: dict) -> str:
        """Convert state dict to a CSV serial command.

        Example: {"lantai_6": "1", "lantai_7": "0"} -> "1,0"
        """
        return ",".join(state[k] for k in sorted(state.keys()))

    @property
    def is_connected(self) -> bool:
        return self._connected