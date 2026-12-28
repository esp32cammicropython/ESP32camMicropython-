# ESP32-CAM Async Suite

A modern, production-ready, asynchronous MicroPython framework for the AI-Thinker ESP32-CAM. 

Built on the official Espressif camera driver, this suite eliminates historical issues like I2C bus lockups and RAM leaks, while introducing true non-blocking multitasking. Record video to an SD card while simultaneously streaming live MJPEG to your browser, all without dropping frames or freezing the web interface.

## 🌟 Key Features

- **Modern Firmware Base**: Powered by the [`cnadler86/micropython-camera-API`](https://github.com/cnadler86/micropython-camera-API), utilizing the official Espressif `esp32-camera` driver.
- **True Async Architecture**: Built with `uasyncio`. The HTTP server, camera capture, and SD card writes yield control, allowing concurrent operations (e.g., live streaming + background video recording).
- **Robust SD Card Management**: Features a module-level Singleton pattern to prevent hardware initialization collisions, ensuring 100% reliable file saving.
- **Multiple App Modes**: Toggle between Live Streamer (Sync/Async), Video Recorder, Motion Detection, Smart Doorbell, Timelapse, and Tank Monitor via a single `config.json` file.
- **Rich Web Interface**: Full-featured dashboard with live diagnostics, battery monitoring, LED controls, OTA file uploads, and a unified Photo/Video gallery.

## 🚀 Quick Start

1. **Flash the Firmware**: Install the precompiled `cnadler86` AI-Thinker firmware (see [INSTALL.md](INSTALL.md)).
2. **Upload the Code**: Transfer the Python files to your ESP32-CAM (see [FILE_STRUCTURE.md](FILE_STRUCTURE.md)).
3. **Configure**: Edit `config.json` with your WiFi credentials and desired app mode.
4. **Reboot**: Press the RST button and navigate to the IP address shown in the serial console.

## 📚 Documentation

- **[INSTALL.md](INSTALL.md)**: Step-by-step guide to flashing firmware and uploading files.
- **[ARCHITECTURE.md](ARCHITECTURE.md)**: Deep dive into the async design, Singleton SD management, and app lifecycle.
- **[CONFIGURATION.md](CONFIGURATION.md)**: Complete reference for `config.json` settings.
- **[FILE_STRUCTURE.md](FILE_STRUCTURE.md)**: Exact directory tree of required files.
- **[KNOWN_ISSUES.md](KNOWN_ISSUES.md)**: Honest assessment of hardware limitations and browser quirks.

## 🛡️ License

Copyright (C) 2026 ESP32-CAM Suite Contributors  
Licensed under the GPL-3.0-or-later. See the LICENSE file for details.
