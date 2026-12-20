import json
import math
import threading
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import serial
import serial.tools.list_ports

from app.database.connection import SessionLocal
from app.services.sensor_service import save_sensor_and_analyze


def _clean_float(val: Any) -> Optional[float]:
    if val is None or val == "" or str(val).strip().lower() in ("null", "none", "nan", "na", "no_data", "-1"):
        return None
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except (TypeError, ValueError):
        return None


def _pick(data: Dict[str, Any], *keys: str) -> Any:
    for k in keys:
        if k in data:
            return data[k]
    return None


def parse_arduino_line(raw_line: str) -> Optional[Dict[str, Any]]:
    """
    Parse a line from Arduino Uno USB Serial.
    Supports tESTING.ino exact JSON format:
      {"nitrogen":37,"phosphorus":0,"potassium":0,"ph":6.50,"moisture":38,"airTemp":26.4,"humidity":52.0,"soilTemp":24.5}
    As well as short keys (N, P, K, temp, soil_temp) and key:value lines.
    Automatically converts tESTING.ino's 0.0 / out-of-range disconnected-sensor fallbacks to None ('No data').
    """
    line = raw_line.strip()
    if not line:
        return None

    parsed: Optional[Dict[str, Any]] = None

    if line.startswith("{") and line.endswith("}"):
        try:
            safe = line.replace(":NaN", ":null").replace(":nan", ":null").replace(":NA", ":null")
            data = json.loads(safe)
            parsed = {
                "device_id": str(data.get("device_id") or "ARDUINO-UNO-USB"),
                "crop": data.get("crop"),
                "soil_type": data.get("soil_type"),
                "area_ha": _clean_float(data.get("area_ha")),
                "N": _clean_float(_pick(data, "N", "n", "nitrogen")),
                "P": _clean_float(_pick(data, "P", "p", "phosphorus", "phosphorous")),
                "K": _clean_float(_pick(data, "K", "k", "potassium")),
                "ph": _clean_float(_pick(data, "ph", "pH")),
                "moisture": _clean_float(_pick(data, "moisture", "M")),
                "soil_temp": _clean_float(_pick(data, "soil_temp", "soilTemp", "ST")),
                "temp": _clean_float(_pick(data, "temp", "airTemp", "air_temp", "temperature", "T")),
                "humidity": _clean_float(_pick(data, "humidity", "H")),
                "rainfall": _clean_float(_pick(data, "rainfall", "rain")),
            }
        except Exception:
            return None
    elif ":" in line:
        parsed = {"device_id": "ARDUINO-UNO-USB"}
        for part in line.split(","):
            if ":" not in part:
                continue
            k, v = part.split(":", 1)
            key = k.strip().lower()
            if key in ("n", "nitrogen"):
                parsed["N"] = _clean_float(v)
            elif key in ("p", "phosphorus", "phosphorous"):
                parsed["P"] = _clean_float(v)
            elif key in ("k", "potassium"):
                parsed["K"] = _clean_float(v)
            elif key == "ph":
                parsed["ph"] = _clean_float(v)
            elif key in ("m", "moisture"):
                parsed["moisture"] = _clean_float(v)
            elif key in ("st", "soil_temp", "soiltemp"):
                parsed["soil_temp"] = _clean_float(v)
            elif key in ("t", "temp", "airtemp", "temperature"):
                parsed["temp"] = _clean_float(v)
            elif key in ("h", "hum", "humidity"):
                parsed["humidity"] = _clean_float(v)
            elif key in ("r", "rain", "rainfall"):
                parsed["rainfall"] = _clean_float(v)
            elif key == "crop":
                parsed["crop"] = v.strip()
            elif key == "soil":
                parsed["soil_type"] = v.strip()
        if len(parsed) <= 1:
            return None

    if not parsed:
        return None

    # --- Detect tESTING.ino disconnected-sensor fallback values -> None ('No data') ---
    # 1. RS485 NPK: when probe is unplugged, readNutrient() returns all 0s (or 255s)
    n_val, p_val, k_val = parsed.get("N"), parsed.get("P"), parsed.get("K")
    if (n_val == 0.0 and p_val == 0.0 and k_val == 0.0) or (n_val == 255.0 and p_val == 255.0 and k_val == 255.0):
        parsed["N"] = None
        parsed["P"] = None
        parsed["K"] = None

    # 2. DHT11: tESTING.ino sets airTemp=0.0 & humidity=0.0 when isnan()
    if parsed.get("temp") == 0.0 and parsed.get("humidity") == 0.0:
        parsed["temp"] = None
        parsed["humidity"] = None

    # 3. DS18B20: tESTING.ino sets soilTemp=0.0 when DEVICE_DISCONNECTED_C (-127)
    if parsed.get("soil_temp") is not None and (parsed["soil_temp"] == 0.0 or parsed["soil_temp"] <= -50.0):
        parsed["soil_temp"] = None

    # 4. Analog pH: floating/grounded pin reads ~0.0 or >10.5 (out of valid soil pH 2.5..10.5)
    if parsed.get("ph") is not None and (parsed["ph"] < 2.5 or parsed["ph"] > 10.5):
        parsed["ph"] = None

    return parsed


class ArduinoSerialManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._serial: Optional[serial.Serial] = None

        self.connected: bool = False
        self.port: Optional[str] = None
        self.baudrate: int = 9600
        self.default_crop: str = "Maize"
        self.default_soil_type: str = "Sandy"
        self.default_area_ha: float = 1.0
        self.packets_received: int = 0
        self.last_packet_at: Optional[str] = None
        self.last_raw_line: Optional[str] = None
        self.last_error: Optional[str] = None

    def list_ports(self) -> List[Dict[str, str]]:
        ports = []
        for p in serial.tools.list_ports.comports():
            ports.append({
                "device": p.device,
                "description": p.description or p.device,
                "hwid": p.hwid or "",
            })
        return ports

    def status(self) -> Dict[str, Any]:
        last_packet_age_seconds: Optional[float] = None
        if self.last_packet_at:
            try:
                ts = datetime.fromisoformat(self.last_packet_at)
                last_packet_age_seconds = round(
                    max(0.0, (datetime.now(timezone.utc) - ts).total_seconds()), 1
                )
            except Exception:
                last_packet_age_seconds = None
        return {
            "connected": self.connected,
            "port": self.port,
            "baudrate": self.baudrate,
            "default_crop": self.default_crop,
            "default_soil_type": self.default_soil_type,
            "default_area_ha": self.default_area_ha,
            "packets_received": self.packets_received,
            "last_packet_at": self.last_packet_at,
            "last_packet_age_seconds": last_packet_age_seconds,
            "last_raw_line": self.last_raw_line,
            "last_error": self.last_error,
        }

    def _open_serial(self, port: str, baudrate: int) -> serial.Serial:
        """Open Windows/Linux USB serial port with flow control disabled to minimize ClearCommError glitches."""
        return serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=1.0,
            write_timeout=0.3,
            dsrdtr=False,
            rtscts=False,
        )

    def start(
        self,
        port: str,
        baudrate: int = 9600,
        crop: str = "Maize",
        soil_type: str = "Sandy",
        area_ha: float = 1.0,
    ) -> Dict[str, Any]:
        self.stop()
        with self._lock:
            self.last_error = None
            try:
                ser = self._open_serial(port=port, baudrate=baudrate)
            except Exception as exc:
                self.connected = False
                msg = str(exc)
                if "PermissionError" in msg or "Access is denied" in msg:
                    self.last_error = (
                        f"Could not open {port}: Port is busy or driver reset ({msg}). "
                        "Close Arduino IDE Serial Monitor, unplug/replug USB if needed, and try again."
                    )
                else:
                    self.last_error = f"Could not open {port}: {msg}"
                raise RuntimeError(self.last_error) from exc

            self._serial = ser
            self.port = port
            self.baudrate = baudrate
            self.default_crop = crop
            self.default_soil_type = soil_type
            self.default_area_ha = area_ha
            self.connected = True
            self._stop_event.clear()

            self._thread = threading.Thread(target=self._read_loop, daemon=True)
            self._thread.start()
        return self.status()

    def stop(self) -> Dict[str, Any]:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        with self._lock:
            if self._serial and self._serial.is_open:
                try:
                    self._serial.close()
                except Exception:
                    pass
            self._serial = None
            self.connected = False
            self.last_error = None
        return self.status()

    def _is_port_attached(self) -> bool:
        if not self.port:
            return False
        return any(p.device == self.port for p in serial.tools.list_ports.comports())

    def _close_current_serial(self) -> None:
        if self._serial is not None:
            try:
                if self._serial.is_open:
                    self._serial.close()
            except Exception:
                pass
            self._serial = None

    def _read_loop(self) -> None:
        # Allow Arduino Uno auto-reset (~1.5s) after opening serial port
        time.sleep(1.5)
        reconnect_attempts = 0
        max_reconnect_attempts = 8

        while not self._stop_event.is_set():
            ser = self._serial
            if ser is None or not ser.is_open:
                if reconnect_attempts >= max_reconnect_attempts or not self.port:
                    break
                reconnect_attempts += 1
                time.sleep(1.5)
                if self._stop_event.is_set():
                    break
                try:
                    self._serial = self._open_serial(self.port, self.baudrate)
                    time.sleep(1.5)
                    self.last_error = None
                    reconnect_attempts = 0
                    continue
                except Exception as exc:
                    self.last_error = (
                        f"USB link interrupted on {self.port} (attempt {reconnect_attempts}/{max_reconnect_attempts}): {exc}"
                    )
                    continue

            try:
                raw_bytes = ser.readline()
                if not raw_bytes:
                    if not self._is_port_attached():
                        self.last_error = f"USB cable disconnected from {self.port}."
                        break
                    continue
                reconnect_attempts = 0
                line = raw_bytes.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                self.last_raw_line = line
                parsed = parse_arduino_line(line)
                if not parsed:
                    continue

                soil_n_val = parsed.get("N")
                soil_p_val = parsed.get("P")
                soil_k_val = parsed.get("K")
                pkt_source = "usb_serial"

                db = SessionLocal()
                try:
                    _, _, computed = save_sensor_and_analyze(
                        db,
                        crop=parsed.get("crop") or self.default_crop,
                        soil_type=parsed.get("soil_type") or self.default_soil_type,
                        soil_n=soil_n_val,
                        soil_p=soil_p_val,
                        soil_k=soil_k_val,
                        ph=parsed.get("ph"),
                        moisture=parsed.get("moisture"),
                        soil_temp=parsed.get("soil_temp"),
                        air_temp=parsed.get("temp"),
                        humidity=parsed.get("humidity"),
                        rainfall=parsed.get("rainfall"),
                        area_ha=parsed.get("area_ha") or self.default_area_ha,
                        device_id=parsed.get("device_id") or f"ARDUINO-UNO-{self.port}",
                        source=pkt_source,
                    )
                    self.packets_received += 1
                    self.last_packet_at = datetime.now(timezone.utc).isoformat()
                    self.last_error = None

                    reply = (
                        f"LCD:{computed['predicted_fertilizer'][:8]} "
                        f"{computed['recommended_product_kg']:.0f}kg|"
                        f"Crop:{computed['recommended_crop'][:9]}\n"
                    )
                    try:
                        ser.write(reply.encode("utf-8"))
                    except Exception:
                        pass
                finally:
                    db.close()
            except serial.SerialException as exc:
                # ClearCommError / cable unplugged / transient Windows USB CDC drop
                self._close_current_serial()
                if self._stop_event.is_set():
                    break
                time.sleep(0.5)
                if not self._is_port_attached():
                    self.last_error = f"USB cable disconnected from {self.port}."
                    break
                reconnect_attempts += 1
                self.last_error = (
                    f"USB serial glitch on {self.port} — reconnecting ({reconnect_attempts}/{max_reconnect_attempts})..."
                )
                if reconnect_attempts >= max_reconnect_attempts:
                    self.last_error = (
                        f"USB connection lost on {self.port}: {exc}. "
                        "Check USB cable power, close Arduino Serial Monitor, and click Connect Arduino USB."
                    )
                    break
                time.sleep(1.5)
            except Exception as exc:
                self.last_error = str(exc)
                time.sleep(0.5)

        self._close_current_serial()
        self.connected = False


serial_manager = ArduinoSerialManager()
