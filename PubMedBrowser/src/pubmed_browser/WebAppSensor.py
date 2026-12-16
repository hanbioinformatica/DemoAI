"""Web dashboard for sensor readings sent by a BBC micro:bit V2 over USB.

Install dependencies with ``python -m pip install flask pyserial``.
Set SENSOR_SERIAL_PORT to the micro:bit's serial port before starting this file.
"""

import math
import os
import threading
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template_string


PAGE = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>micro:bit Sensor Dashboard</title>
    <style>
      body { font: 1rem system-ui, sans-serif; margin: 2rem auto; max-width: 42rem; padding: 0 1rem; }
      h1 { margin-bottom: .25rem; }
      #status { color: #555; }
      .readings { display: flex; flex-wrap: wrap; gap: 1rem; margin-top: 1.5rem; }
      .card { border: 1px solid #ccc; border-radius: .75rem; flex: 1 1 12rem; padding: 1rem; }
      .value { font-size: 2rem; font-weight: 650; }
    </style>
  </head>
  <body>
    <h1>micro:bit Sensor Dashboard</h1>
    <p id="status" role="status">Connecting to sensor...</p>
    <main class="readings">
      <section class="card">
        <h2>Light level</h2>
        <div class="value"><span id="light">--</span> / 255</div>
      </section>
      <section class="card">
        <h2>Temperature</h2>
        <div class="value"><span id="temperature">--</span> °C</div>
      </section>
    </main>
    <script>
      async function refreshReadings() {
        const status = document.getElementById("status");
        try {
          const response = await fetch("/api/sensor", { cache: "no-store" });
          const result = await response.json();
          if (result.data) {
            document.getElementById("light").textContent = result.data.light_level;
            document.getElementById("temperature").textContent =
              result.data.temperature_c.toFixed(1);
          }
          status.textContent = result.error || (result.connected && result.data
            ? "Connected · updated " + result.data.received_at
            : result.connected
              ? "Connected · waiting for the first reading..."
              : "Waiting for sensor data...");
        } catch (_error) {
          status.textContent = "Could not reach the sensor web app.";
        }
      }
      refreshReadings();
      window.setInterval(refreshReadings, 1000);
    </script>
  </body>
</html>
"""


class SensorReader:
    """Maintain the latest valid reading from the micro:bit serial stream."""

    def __init__(self, port: str | None, baudrate: int = 115200) -> None:
        self.port = port
        self.baudrate = baudrate
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._data: dict[str, int | float | str] | None = None
        self._error: str | None = None
        self._connected = False

    def start(self) -> None:
        if not self.port:
            self._error = "Set SENSOR_SERIAL_PORT to the micro:bit serial port."
            return
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            return {
                "connected": self._connected,
                "error": self._error,
                "data": self._data.copy() if self._data is not None else None,
            }

    def _read_loop(self) -> None:
        try:
            import serial
        except ImportError:
            with self._lock:
                self._error = "pyserial is required; install it with: python -m pip install pyserial"
            return

        while not self._stop_event.is_set():
            try:
                with serial.Serial(
                    self.port,
                    self.baudrate,
                    timeout=1,
                ) as connection:
                    with self._lock:
                        self._connected = True
                        self._error = None
                    while not self._stop_event.is_set():
                        line = connection.readline()
                        if not line:
                            continue
                        self._consume_line(line)
            except (serial.SerialException, OSError) as error:
                with self._lock:
                    self._connected = False
                    self._error = f"Cannot read {self.port}: {error}"
                self._stop_event.wait(2)

    def _consume_line(self, line: bytes) -> None:
        import json

        try:
            reading = json.loads(line.decode("utf-8").strip())
            light = reading["light_level"]
            temperature = reading["temperature_c"]
            if (
                isinstance(light, bool)
                or not isinstance(light, (int, float))
                or isinstance(temperature, bool)
                or not isinstance(temperature, (int, float))
                or not math.isfinite(light)
                or not math.isfinite(temperature)
            ):
                raise ValueError("sensor values must be finite numbers")
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError):
            with self._lock:
                self._error = "Received invalid sensor data from the micro:bit."
            return

        with self._lock:
            self._data = {
                "light_level": light,
                "temperature_c": temperature,
                "received_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            self._error = None


def create_app(serial_port: str | None = None) -> Flask:
    app = Flask(__name__)
    reader = SensorReader(
        serial_port if serial_port is not None else os.getenv("SENSOR_SERIAL_PORT")
    )
    reader.start()

    @app.get("/")
    def index():
        return render_template_string(PAGE)

    @app.get("/api/sensor")
    def sensor_data():
        snapshot = reader.snapshot()
        status_code = 200 if snapshot["data"] is not None else 503
        return jsonify(snapshot), status_code

    return app


def main() -> None:
    app = create_app()
    app.run(
        host=os.getenv("SENSOR_WEB_HOST", "127.0.0.1"),
        port=int(os.getenv("SENSOR_WEB_PORT", "5000")),
        debug=False,
    )


if __name__ == "__main__":
    main()
