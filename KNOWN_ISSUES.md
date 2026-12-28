
```markdown
# KNOWN_ISSUES.md

# Known Issues & Design Trade-offs

This document tracks legitimate hardware limitations and architectural trade-offs of the ESP32-CAM Suite. 

> **Good News:** With the migration to the `cnadler86/micropython-camera-API` (backed by the official Espressif `esp32-camera` driver), historical issues like **I2C bus lockups**, **RAM leaks during long-running loops**, and **manual PWDN reset hacks** have been permanently resolved.

## 1. Hardware & Memory Limitations
- **Resolution Limits (Classic ESP32)**: The AI-Thinker board has 4MB of PSRAM. While the new driver is highly optimized, attempting to capture UXGA (1600x1200) or higher resolutions in raw RGB/YUV formats will cause Out-Of-Memory (OOM) crashes. **Always use JPEG format for resolutions above QVGA.**
- **SD Card `os.statvfs` Quirk**: The ESP-IDF FAT32 driver occasionally reports suspiciously small total sizes (e.g., 2MB) via `os.statvfs`. This is a known firmware reporting quirk. The actual read/write functionality and available space remain completely unaffected.

## 2. Browser Video Playback
- **MJPEG in Browsers**: The video recorder saves files as `.mjpeg` (a raw sequence of JPEG frames). Modern browsers (Chrome, Edge) have largely dropped native support for the `video/x-motion-jpeg` MIME type in HTML5 `<video>` tags. 
  - **Workaround**: Download the `.mjpeg` file from the gallery and open it in **VLC Media Player**, which handles the format flawlessly. Firefox and Safari may play it natively.

## 3. Architectural Trade-offs
- **Blocking MJPEG Stream**: While the HTTP server is async, serving the `/mjpeg` stream is a continuous loop. The web UI is designed to gracefully handle this, but custom integrations should close the stream connection before requesting a `/capture` snapshot to ensure optimal resource allocation.
- **OTA Upload Size Limit**: The web-based OTA uploader (`/api/upload`) is intended for small configuration files (e.g., `config.json`). Due to MicroPython's memory constraints, uploading files larger than ~4KB via the web UI may fail. **Always use Thonny, `mpremote`, or `ampy` to upload Python scripts.**

## 4. Firmware Best Practices
- **First-Boot Stabilization**: On a cold boot, the camera sensor requires ~500-800ms to stabilize. Apps include brief `time.sleep_ms()` delays after changing resolutions to accommodate this. Do not remove these delays.
- **Deep Sleep Teardown**: Apps that use `machine.deepsleep()` explicitly call `cam.deinit()` and `wifi.stop()` beforehand. If you write custom apps, always mirror this teardown sequence to prevent I2C bus hangs on wake.
