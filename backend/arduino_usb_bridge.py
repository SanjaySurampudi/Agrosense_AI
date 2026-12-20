"""
Standalone Arduino Uno USB Serial -> AgroSense AI Localhost Bridge.
Usage:
    .\.venv\Scripts\python.exe arduino_usb_bridge.py --port COM3 --baud 9600 --crop Maize --soil Sandy
"""
import argparse
import time
import requests
import serial
import serial.tools.list_ports

from app.services.serial_service import parse_arduino_line


def main():
    parser = argparse.ArgumentParser(description="Bridge Arduino Uno USB Serial to AgroSense AI localhost")
    parser.add_argument("--port", help="Serial COM port (e.g. COM3 or /dev/ttyACM0)")
    parser.add_argument("--baud", type=int, default=9600, help="Baud rate (default: 9600)")
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/sensors/ingest", help="Localhost ingest endpoint")
    parser.add_argument("--crop", default="Maize", help="Default crop if not sent by Arduino")
    parser.add_argument("--soil", default="Sandy", help="Default soil type (Sandy, Loamy, Black, Red, Clayey)")
    parser.add_argument("--area", type=float, default=1.0, help="Field area in hectares")
    args = parser.parse_args()

    if not args.port:
        ports = list(serial.tools.list_ports.comports())
        if not ports:
            print("No USB serial ports detected. Plug in your Arduino Uno via USB and retry.")
            return
        print("Available USB Serial Ports:")
        for idx, p in enumerate(ports):
            print(f"  [{idx}] {p.device} - {p.description}")
        args.port = ports[0].device
        print(f"Auto-selecting first port: {args.port}")

    print(f"Opening {args.port} @ {args.baud} baud -> forwarding to {args.url}")
    with serial.Serial(args.port, args.baud, timeout=1.0) as ser:
        time.sleep(1.8)  # wait for Arduino Uno reset
        while True:
            raw = ser.readline().decode("utf-8", errors="replace").strip()
            if not raw:
                continue
            print("USB RX:", raw)
            parsed = parse_arduino_line(raw)
            if not parsed:
                continue

            payload = {
                "device_id": parsed.get("device_id") or f"ARDUINO-UNO-{args.port}",
                "crop": parsed.get("crop") or args.crop,
                "soil_type": parsed.get("soil_type") or args.soil,
                "area_ha": parsed.get("area_ha") or args.area,
                "N": parsed.get("N"),
                "P": parsed.get("P"),
                "K": parsed.get("K"),
                "ph": parsed.get("ph"),
                "moisture": parsed.get("moisture"),
                "soil_temp": parsed.get("soil_temp"),
                "temp": parsed.get("temp"),
                "humidity": parsed.get("humidity"),
                "rainfall": parsed.get("rainfall"),
                "source": "usb_serial",
            }
            try:
                resp = requests.post(args.url, json=payload, timeout=10)
                if resp.ok:
                    res = resp.json()
                    print(
                        f"Analyzed -> Fertilizer: {res['predicted_fertilizer']} ({res['confidence_pct']}%) | "
                        f"Crop: {res['recommended_crop']} | Missing: {res['missing_sensors']}"
                    )
                    lcd_msg = f"LCD:{res['predicted_fertilizer'][:8]} {res['recommended_product_kg']:.0f}kg|Crop:{res['recommended_crop'][:9]}\n"
                    ser.write(lcd_msg.encode("utf-8"))
                else:
                    print("Server error:", resp.status_code, resp.text)
            except Exception as exc:
                print("HTTP error:", exc)


if __name__ == "__main__":
    main()
