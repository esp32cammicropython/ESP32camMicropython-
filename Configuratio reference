# Configuration Reference

The behavior of the ESP32-CAM Suite is entirely controlled by `/config.json`. 

## Key Settings

### Application Mode

```json
"app": {
  "mode": "video" 
}
```

Available modes:
- `streamer`: Legacy synchronous live streamer.
- `streamer_async`: High-performance async live streamer.
- `video`: Async live streamer with background MJPEG video recording.
- `motion`: Software motion detection with async alerts.
- `doorbell`: Deep-sleep wake-on-pin smart doorbell.
- `timelapse`: Interval-based photography.
- `tank_monitor`: Ultrasonic distance + periodic snapshot monitoring.

### Camera Settings

```json
"camera": {
  "frame_size": "QVGA",
  "quality": 50,
  "hmirror": false,
  "vflip": false
}
```

> **⚠️ Important**: The `quality` parameter now uses a **0–100 scale** (higher = better quality), matching the official Espressif driver. Legacy 1–63 values are automatically mapped by the wrapper, but new configurations should use 0–100. For video recording, `QVGA` at `50` provides the best balance of FPS and file size.

### WiFi Settings

```json
"wifi": {
  "mode": "sta",
  "sta": {
    "ssid": "YOUR_WIFI_SSID",
    "password": "YOUR_WIFI_PASSWORD",
    "hostname": "esp32cam",
    "reconnect": true
  }
}
```

### SD Card Settings

```json
"sd": {
  "enabled": true,
  "mount_point": "/sd",
  "gallery_dir": "/sd/captures"
}
```

Ensure your SD card is formatted as **FAT32**. The Singleton manager will automatically create the `gallery_dir` if it does not exist.

### Video Recorder Settings (Implicit)

When `mode` is `"video"`, the recorder defaults to **5 FPS** with a **300-second (5 minute)** safety limit per recording. These are hardcoded in `video_app.py` to prevent runaway SD card filling, but can be adjusted in the source code if needed.
