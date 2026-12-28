# Installation Guide

This guide will walk you through flashing the correct firmware and uploading the MicroPython files to your AI-Thinker ESP32-CAM.

## 1. Flash the Required Firmware

This project **requires** the modern `cnadler86/micropython-camera-API` firmware. Older firmware versions will not work due to API changes.

### Option A: Web Flasher (Recommended)
1. Go to the [ESP Web Flasher](https://esp.huhn.me/)
2. Connect your ESP32-CAM via a reliable USB-to-Serial adapter (ensure GPIO 0 is pulled LOW to enter boot mode).
3. Select the **AI-Thinker ESP32-CAM** profile.
4. Click "Connect" and follow the prompts to flash the precompiled firmware.

### Option B: Command Line (esptool.py)
1. Download the latest `firmware-ESP32_GENERIC_AI_THINKER-*.bin` from the [cnadler86 Releases Page](https://github.com/cnadler86/micropython-camera-API/releases).
2. Put your ESP32-CAM into boot mode (hold GPIO 0 to GND, press RST, release GPIO 0).
3. Run the following commands:

```bash
# Erase existing flash (CRITICAL when switching firmware)
esptool.py --chip esp32 --port /dev/ttyUSB0 erase_flash

# Flash the new firmware
esptool.py --chip esp32 --port /dev/ttyUSB0 --baud 460800 \
  write_flash -z 0x1000 path/to/downloaded_firmware.bin
