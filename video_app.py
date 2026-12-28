"""
Async Video Recorder Application.

Records MJPEG video to the SD card in a background async task,
allowing the live stream and web UI to remain fully responsive.

Copyright (C) 2026 ESP32-CAM Suite Contributors
License: GPL-3.0-or-later
"""

import uasyncio as asyncio
import os
import time
import gc
from esp32cam import get_logger
from esp32cam.board import Board
from esp32cam.camera_async import AsyncCamera
from esp32cam.led import LED
from esp32cam.wifi import WiFiManager
from esp32cam.httpd_async import AsyncHTTPServer
from esp32cam.diagnostics import Diagnostics

log = get_logger("video_app")


class VideoRecorder:
    """Manages background MJPEG video recording."""
    
    def __init__(self, camera, gallery_dir="/sd/captures"):
        self.camera = camera
        self.gallery_dir = gallery_dir
        self.is_recording = False
        self.task = None
        self.filename = None
        self.fps = 5
        self.max_duration = 60  # seconds

    async def start(self, fps=5, duration=60):
        """Start video recording."""
        if self.is_recording:
            return {"status": "error", "message": "Already recording"}
        
        # Generate timestamp-based filename
        timestamp = time.strftime("%Y%m%d-%H%M%S", time.localtime())
        self.filename = f"video_{timestamp}.mjpeg"
        self.fps = fps
        self.max_duration = duration
        self.is_recording = True
        
        # Ensure gallery directory exists
        try:
            os.mkdir(self.gallery_dir)
        except OSError:
            pass  # Already exists
        
        # Start background recording task
        self.task = asyncio.create_task(self._record_loop())
        log.info("Started recording: %s at %d FPS for %d seconds", 
                 self.filename, self.fps, self.max_duration)
        return {"status": "ok", "message": "Recording started", "file": self.filename}

    async def stop(self):
        """Stop video recording."""
        if not self.is_recording:
            return {"status": "error", "message": "Not recording"}
        
        log.info("Stopping recording...")
        self.is_recording = False
        
        # Cancel the background task
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        
        log.info("Recording stopped: %s", self.filename)
        return {"status": "ok", "message": "Recording stopped", "file": self.filename}

    def get_status(self):
        """Get current recording status."""
        return {
            "is_recording": self.is_recording,
            "filename": self.filename,
            "fps": self.fps
        }

    async def _record_loop(self):
        """Background task that captures and saves frames."""
        filepath = self.gallery_dir + "/" + self.filename
        interval = 1.0 / self.fps
        start_time = time.time()
        frame_count = 0
        
        log.info("Recording loop started. Target: %d FPS, Max: %ds", 
                 self.fps, self.max_duration)
        
        try:
            with open(filepath, "ab") as f:
                while self.is_recording and (time.time() - start_time) < self.max_duration:
                    loop_start = time.ticks_ms()
                    
                    # 1. ASYNC CAPTURE (Yields to event loop, allowing MJPEG stream to work!)
                    jpeg = await self.camera.capture()
                    
                    if jpeg:
                        # 2. Write frame to SD card
                        f.write(jpeg)
                        frame_count += 1
                        
                        # Log progress every 10 frames
                        if frame_count % 10 == 0:
                            log.debug("Recorded %d frames", frame_count)
                    
                    # 3. Yield control to keep the system responsive and control FPS
                    elapsed = time.ticks_diff(time.ticks_ms(), loop_start) / 1000.0
                    sleep_time = max(0.05, interval - elapsed)  # Minimum 50ms yield
                    await asyncio.sleep(sleep_time)
                    
        except asyncio.CancelledError:
            log.info("Recording task cancelled")
        except Exception as e:
            log.error("Recording error: %s", e)
        finally:
            self.is_recording = False
            log.info("Recording finished. Saved %d frames to %s", 
                     frame_count, self.filename)


async def _run_async(cfg):
    """The actual async execution loop."""
    board = Board(cfg.get("board.variant", "ai_thinker"))
    led = LED(board)
    if led.is_available():
        led.blink(times=2, on_ms=100, off_ms=100)

    # Connect to WiFi
    log.info("Setting up WiFi...")
    wifi = WiFiManager()
    mode = cfg.get("wifi.mode", "sta")

    if mode == "sta":
        ssid = cfg.get("wifi.sta.ssid")
        password = cfg.get("wifi.sta.password")
        hostname = cfg.get("wifi.sta.hostname", "esp32cam-video")
        if ssid:
            gc.collect()
            if not wifi.start_sta(ssid, password, hostname=hostname, timeout=15,
                                  sync_ntp=True, ntp_offset=cfg.get("ntp.timezone_offset", 0)):
                log.warning("STA failed -> falling back to AP")
                mode = "ap"
        else:
            mode = "ap"

    if mode == "ap":
        wifi.start_ap(cfg.get("wifi.ap.ssid", "ESP32CAM-Video"), 
                      cfg.get("wifi.ap.password", ""))

    ip_address = wifi.get_ip()
    log.info("Network ready. IP: %s", ip_address)
    if led.is_available():
        led.on()

    diagnostics = Diagnostics(wifi_manager=wifi)

    # Initialize camera (use QVGA and lower quality for better video FPS)
    log.info("Initializing async camera...")
    cam = AsyncCamera(board)
    try:
        gc.collect()
        await cam.init(frame_size=cfg.get("camera.frame_size", "QVGA"),
                       quality=cfg.get("camera.quality", 50))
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

    # Initialize Video Recorder
    gallery_dir = cfg.get("sd.gallery_dir", "/sd/captures")
    video_recorder = VideoRecorder(camera=cam, gallery_dir=gallery_dir)

    # Start Async HTTP Server with video recorder integration
    port = cfg.get("httpd.port", 80)
    server = AsyncHTTPServer(camera=cam, led=led, config=cfg, 
                             diagnostics=diagnostics, video_recorder=video_recorder)
    await server.start(port=port)

    log.info("========================================")
    log.info(" VIDEO RECORDER READY!")
    log.info(" Open:  http://%s/", ip_address)
    log.info("========================================")

    try:
        await server.serve_forever()
    except asyncio.CancelledError:
        l