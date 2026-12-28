
```markdown
# ARCHITECTURE.md

# Architecture & Design Decisions

This project represents a significant architectural upgrade from legacy ESP32-CAM MicroPython projects. Below are the core design principles that ensure stability and performance.

## 1. Modern Camera Driver
We utilize the `cnadler86` firmware, which wraps the official Espressif `esp32-camera` C driver. This eliminates the need for manual PWDN pin toggling, resolves historical I2C bus lockups, and provides proper memory management via `free_buffer()`.

## 2. Asynchronous Execution (`uasyncio`)
Legacy synchronous code blocks the main thread during camera capture or SD card writes, causing the web server to freeze. This suite uses `uasyncio` to achieve true concurrency:
- **Async Camera Wrapper**: `/lib/esp32cam/camera_async.py` provides an `await cam.capture()` interface. It yields control to the event loop, allowing the HTTP server to serve MJPEG frames to other clients simultaneously.
- **Async HTTP Server**: `/lib/esp32cam/httpd_async.py` handles multiple concurrent web requests without blocking. The MJPEG stream runs as a background task.

## 3. Singleton SD Card Management
A common pitfall in MicroPython is creating multiple instances of an SD card manager, leading to `ESP_ERR_INVALID_STATE` hardware collisions. 
- Our `/lib/esp32cam/sd.py` uses a **module-level Singleton pattern**. 
- Global state variables (`_is_mounted`, `_sd_instance`) ensure that the hardware is initialized exactly *once*. Subsequent calls from different apps (e.g., `video_app` and `httpd_async`) safely bypass hardware initialization and simply verify the OS mount point.

## 4. Modular App Launcher
The `/main.py` launcher is completely decoupled from app logic. It reads `config.json` and dynamically imports the requested app module. Each app exposes a standard `run(cfg)` function. Async apps internally call `uasyncio.run()`, keeping the launcher simple and robust.

## 5. Graceful Degradation
If an async app crashes, the launcher catches the exception and automatically falls back to a safe-mode AP streamer, preventing boot loops and ensuring the device remains accessible for troubleshooting.
