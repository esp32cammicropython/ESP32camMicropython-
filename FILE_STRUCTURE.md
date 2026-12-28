
```markdown
# FILE_STRUCTURE.md

# File Structure

When uploading to your ESP32-CAM, your device's filesystem must match this exact structure. 

```text
/
├── boot.py                          # Minimal boot script (intentionally empty of logic)
├── main.py                          # App launcher and crash fallback handler
├── config.json                      # Your personalized configuration
│
├── apps/
│   ├── __init__.py                  # Package marker
│   ├── setup_app.py                 # Captive portal setup wizard
│   ├── streamer_app.py              # Legacy sync streamer
│   ├── streamer_app_async.py        # High-performance async streamer
│   ├── video_app.py                 # Async streamer + background video recording
│   ├── doorbell_app.py              # Deep-sleep doorbell
│   ├── motion_app.py                # Async motion detection
│   ├── timelapse_app.py             # Interval photography
│   └── tank_app.py                  # Ultrasonic tank monitor
│
└── lib/
    └── esp32cam/
        ├── __init__.py              # Package marker
        ├── camera.py                # Sync camera wrapper with quality mapping
        ├── camera_async.py          # Async camera wrapper (uasyncio compatible)
        ├── httpd_async.py           # Full-featured async HTTP server & Web UI
        ├── sd.py                    # Singleton SD card manager (collision-proof)
        ├── config.py                # Config loader with 0-100 quality validation
        ├── board.py                 # Board variant definitions
        ├── wifi.py                  # WiFi connection manager
        ├── led.py                   # Flash LED controller
        ├── battery.py               # ADC battery monitor
        ├── diagnostics.py           # RAM, Uptime, and SD stats aggregator
        ├── mqtt.py                  # MQTT telemetry publisher
        ├── ntp.py                   # Time synchronization
        ├── utils.py                 # Base64 and webhook helpers
        └── log.py                   # Unified logging formatter
