"""
ESP32-CAM Software Motion Detection Application.

Copyright (C) 2026 ESP32-CAM Suite Contributors
License: GPL-3.0-or-later
"""

import machine
import time
import gc
from esp32cam import get_logger
from esp32cam.board import Board
from esp32cam.camera import Camera
from esp32cam.led import LED
from esp32cam.wifi import WiFiManager
from esp32cam.utils import image_to_base64, send_webhook_json
from esp32cam.sd import SDManager
from esp32cam.mqtt import MQTTManager
from esp32cam.battery import BatteryMonitor

try:
    from esp32cam.ha_discovery import HADiscovery
    HA_AVAILABLE = True
except ImportError:
    HA_AVAILABLE = False

log = get_logger("motion")

DEFAULT_THRESHOLD = 1500
DEFAULT_COOLDOWN = 10
DEFAULT_CHECK_MS = 500

def calculate_motion_score(frame1, frame2):
    score = 0
    length = len(frame1)
    if length != len(frame2):
        return 0
    for i in range(0, length, 4):
        d = frame1[i] - frame2[i]
        if d < 0:
            d = -d
        score += d
    return score

def run(cfg):
    log.info("=== Motion Detection App Starting ===")
    
    board = Board(cfg.get("board.variant", "ai_thinker"))
    led = LED(board)
    
    log.info("Connecting to WiFi...")
    wifi = WiFiManager()
    connected = False
    ssid = cfg.get("wifi.sta.ssid")
    password = cfg.get("wifi.sta.password")
    if ssid and password:
        gc.collect()
        connected = wifi.start_sta(ssid, password, hostname="motion-cam", timeout=15, 
                                   sync_ntp=True, ntp_offset=cfg.get("ntp.timezone_offset", 0))
    else:
        log.warning("No WiFi credentials configured")

    mqtt = None
    if connected and cfg.get("mqtt.enabled", False):
        try:
            mqtt = MQTTManager(cfg)
            if mqtt.connect():
                if HA_AVAILABLE:
                    ha = HADiscovery(mqtt, cfg)
                    ha.publish_camera_discovery()
                    ha.publish_binary_sensor_discovery("Motion", "motion_state")
                else:
                    log.info("HA Discovery skipped (module not installed)")
        except Exception as e:
            log.error("MQTT setup failed: %s", e)

    battery = None
    if cfg.get("battery.enabled", False):
        try:
            battery = BatteryMonitor(
                adc_pin=cfg.get("battery.adc_pin", 34),
                divider_ratio=cfg.get("battery.divider_ratio", 2.0)
            )
            log.info("Battery monitor initialized on GPIO %d", cfg.get("battery.adc_pin", 34))
        except Exception as e:
            log.error("Battery monitor init failed: %s", e)

    threshold = cfg.get("motion.threshold", DEFAULT_THRESHOLD)
    cooldown = cfg.get("motion.cooldown_seconds", DEFAULT_COOLDOWN)
    check_ms = cfg.get("motion.check_interval_ms", DEFAULT_CHECK_MS)
    
    log.info("Motion threshold: %d | Cooldown: %ds", threshold, cooldown)
    
    cam = Camera(board)
    try:
        gc.collect()
        cam.init(frame_size="QQVGA", quality=10)
    except Exception as e:
        log.error("Camera init failed: %s", e)
        return

    log.info("Camera ready. Watching for motion at QQVGA...")
    last_alert_time = 0
    
    gc.collect()
    prev_frame = cam.capture()
    
    hi_res = cfg.get("camera.frame_size", "SVGA")
    high_quality = cfg.get("camera.quality", 85)

    while True:
        try:
            time.sleep_ms(check_ms)
            gc.collect()
            
            curr_frame = cam.capture()
            if curr_frame is None or prev_frame is None:
                prev_frame = curr_frame
                continue
            
            score = calculate_motion_score(prev_frame, curr_frame)
            
            now = time.time()
            if score > threshold and (now - last_alert_time) > cooldown:
                log.info("MOTION DETECTED! (Score: %d)", score)
                
                if led.is_available():
                    led.flash(200)
                
                log.info("Switching to high-res (%s)...", hi_res)
                cam.set_frame_size(hi_res)
                cam.set_quality(high_quality)
                time.sleep_ms(800)
                gc.collect()
                
                log.info("Capturing high-res alert image...")
                jpeg = cam.capture()
                
                if jpeg:
                    log.info("Alert image captured (%d bytes)", len(jpeg))
                    
                    batt_voltage = 0.0
                    batt_percent = 0
                    if battery:
                        batt_voltage = battery.get_voltage()
                        batt_percent = battery.get_percentage()
                        log.info("Battery: %.2fV (%d%%)", batt_voltage, batt_percent)
                    
                    if cfg.get("sd.enabled", True):
                        try:
                            sd = SDManager()
                            if sd.mount():
                                sd.save_image(jpeg, prefix="motion")
                        except Exception as e:
                            log.error("SD save failed: %s", e)
                    
                    if connected and cfg.get("webhook.enabled"):
                        url = cfg.get("webhook.url")
                        if url:
                            b64 = image_to_base64(jpeg)
                            if b64:
                                payload = {
                                    "device": "esp32cam-motion",
                                    "event": "motion_detected",
                                    "timestamp": time.time(),
                                    "image_base64": b64,
                                    "battery_voltage": batt_voltage,
                                    "battery_percent": batt_percent
                                }
                                send_webhook_json(url, payload, timeout=10)
                            del b64
                            gc.collect()
                    
                    if mqtt and mqtt.connected:
                        try:
                            mqtt.publish_image("image", jpeg)
                            mqtt.publish("%s/motion_state" % mqtt.prefix, b"ON")
                            if battery:
                                mqtt.publish("%s/battery" % mqtt.prefix, str(batt_percent).encode('utf-8'))
                            time.sleep(2)
                            mqtt.publish("%s/motion_state" % mqtt.prefix, b"OFF")
                        except Exception as e:
                            log.error("MQTT alert failed: %s", e)
                else:
                    log.error("High-res capture returned empty!")
                
                log.info("Returning to low-res motion watchdog...")
                cam.set_frame_size("QQVGA")
                cam.set_quality(10)
                time.sleep_ms(300)
                gc.collect()
                
                prev_frame = cam.capture()
                last_alert_time = time.time()
                
            else:
                prev_frame = curr_frame
                
        except Exception as e:
            log.error("Motion loop error: %s", e)
            time.sleep(1)
            gc.collect()