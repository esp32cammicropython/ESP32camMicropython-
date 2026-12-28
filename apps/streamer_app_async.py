"""
Async Streamer app: live MJPEG stream + control panel with diagnostics.

Uses uasyncio for non-blocking HTTP serving and true async camera capture.
Wrapped in a synchronous run() function for seamless integration with main.py.

Copyright (C) 2026 ESP32-CAM Suite Contributors
License: GPL-3.0-or-later
"""

import uasyncio as asyncio
import gc
from esp32cam import get_logger
from esp32cam.board import Board
from esp32cam.camera_async import AsyncCamera
from esp32cam.led import LED
from esp32cam.wifi import WiFiManager
from esp32cam.httpd_async import AsyncHTTPServer
from esp32cam.battery import BatteryMonitor
from esp32cam.diagnostics import Diagnostics

log = get_logger("streamer_async")

async def _run_async(cfg):
    """The actual async execution loop."""
    board = Board(cfg.get("board.variant", "ai_thinker"))

    led = LED(board)
    if led.is_available():
        led.blink(times=2, on_ms=100, off_ms=100)

    battery = BatteryMonitor(cfg)

    log.info("Setting up WiFi...")
    wifi = WiFiManager()
    mode = cfg.get("wifi.mode", "sta")

    if mode == "sta":
        ssid = cfg.get("wifi.sta.ssid")
        password = cfg.get("wifi.sta.password")
        hostname = cfg.get("wifi.sta.hostname", "esp32cam")
        if ssid:
            gc.collect()
            if not wifi.start_sta(ssid, password, hostname=hostname, timeout=15,
                                  sync_ntp=True, ntp_offset=cfg.get("ntp.timezone_offset", 0)):
                log.warning("STA failed -> falling back to AP")
                mode = "ap"
        else:
            mode = "ap"

    if mode == "ap":
        wifi.start_ap(cfg.get("wifi.ap.ssid", "ESP32CAM-Stream"),
                      cfg.get("wifi.ap.password", ""))

    ip_address = wifi.get_ip()
    log.info("Network ready. IP: %s", ip_address)
    if led.is_available():
        led.on()

    diagnostics = Diagnostics(wifi_manager=wifi)

    log.info("Initializing async camera...")
    cam = AsyncCamera(board)
    try:
        gc.collect()
        await cam.init(frame_size=cfg.get("camera.frame_size", "SVGA"),
                       quality=cfg.get("camera.quality", 85))
        if cfg.get("camera.hmirror"):
            await cam.set_hmirror(True)
        if cfg.get("camera.vflip"):
            await cam.set_vflip(True)
    except Exception as e:
        log.error("Camera init failed: %s", e)
        if led.is_available():
            while True:
                led.flash(100)
                await asyncio.sleep(0.1)
        return

    port = cfg.get("httpd.port", 80)
    server = AsyncHTTPServer(camera=cam, led=led, config=cfg, 
                             battery=battery, diagnostics=diagnostics)
    await server.start(port=port)

    log.info("========================================")
    log.info(" READY! Open:  http://%s/", ip_address)
    log.info("========================================")

    try:
        await server.serve_forever()
    except asyncio.CancelledError:
        log.info("Shutting down async server...")
    finally:
        server.stop()
        cam.deinit()
        if led.is_available():
            led.off()
        wifi.stop()

def run(cfg):
    """
    Synchronous wrapper to launch the async app.
    This allows main.py to call app.run(cfg) without knowing it's async.
    """
    try:
        asyncio.run(_run_async(cfg))
    except KeyboardInterrupt:
        log.info("Async app interrupted by user")
    except Exception as e:
        log.critical("Async app crashed: %s", e)
        # Fallback to safe mode AP streamer if async fails completely
        log.info("Falling back to safe mode AP streamer...")
        try:
            cfg.set("wifi.mode", "ap")
            from apps import streamer_app
            streamer_app.run(cfg)
        except Exception as e2:
            log.critical("Safe mode also failed: %s", e2)