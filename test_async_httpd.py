"""
Test script for async HTTP server with WiFi connection.

Starts the async server and runs a background heartbeat task
to demonstrate concurrent operation.

Copyright (C) 2026 ESP32-CAM Suite Contributors
License: GPL-3.0-or-later
"""

import uasyncio as asyncio
import gc
import time
import network
from esp32cam.board import Board
from esp32cam.camera_async import AsyncCamera
from esp32cam.httpd_async import AsyncHTTPServer
from esp32cam.led import LED

# WiFi credentials - EDIT THESE
WIFI_SSID = "IZZI-A4EE-5G"
WIFI_PASSWORD = "A0687EC1A4EE"

async def connect_wifi():
    """Connect to WiFi."""
    print("Connecting to WiFi...")
    sta = network.WLAN(network.STA_IF)
    sta.active(True)
    
    if sta.isconnected():
        print(f"✓ Already connected to {sta.ifconfig()[0]}")
        return True
    
    sta.connect(WIFI_SSID, WIFI_PASSWORD)
    
    # Wait for connection
    timeout = 15
    start = time.time()
    while not sta.isconnected():
        if time.time() - start > timeout:
            print("✗ WiFi connection timeout")
            return False
        print(".", end="")
        await asyncio.sleep(0.5)
    
    ip = sta.ifconfig()[0]
    print(f"\n✓ Connected to WiFi! IP: {ip}")
    return True

async def heartbeat():
    """Background task that prints a heartbeat every 5 seconds."""
    count = 0
    while True:
        count += 1
        print(f"[Heartbeat] Async server running... ({count})")
        print(f"  Free RAM: {gc.mem_free() // 1024} KB")
        await asyncio.sleep(5)

async def run_test():
    """Run the async HTTP server test."""
    print("=== Async HTTP Server Test ===")
    print()
    
    # Connect to WiFi first
    if not await connect_wifi():
        print("Failed to connect to WiFi. Check credentials.")
        return
    
    board = Board("ai_thinker")
    led = LED(board)
    
    # Initialize camera
    print("Initializing async camera...")
    cam = AsyncCamera(board)
    await cam.init(frame_size="QVGA", quality=85)
    print("✓ Camera initialized")
    print()
    
    # Start async HTTP server
    print("Starting async HTTP server...")
    server = AsyncHTTPServer(camera=cam, led=led)
    await server.start(port=80)
    print("✓ Server started on port 80")
    print()
    
    # Get IP address
    sta = network.WLAN(network.STA_IF)
    ip = sta.ifconfig()[0]
    print(f"✓ Connect to: http://{ip}/")
    print()
    
    print("Server is running. Background heartbeat will print every 5 seconds.")
    print("Open the URL in your browser to test the async server.")
    print("Try these endpoints:")
    print(f"  - http://{ip}/          (Control Panel)")
    print(f"  - http://{ip}/stream    (Live MJPEG Stream)")
    print(f"  - http://{ip}/capture   (Single Snapshot)")
    print(f"  - http://{ip}/api/status (JSON Status)")
    print()
    print("Press Ctrl+C to stop.")
    print()
    
    # Run server and heartbeat concurrently
    try:
        await asyncio.gather(
            server.serve_forever(),
            heartbeat()
        )
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        server.stop()
        cam.deinit()
        print("Server stopped")

def main():
    """Run the test."""
    try:
        asyncio.run(run_test())
    except KeyboardInterrupt:
        print("\nTest interrupted")
    except Exception as e:
        print(f"\nTest failed: {e}")
        import sys
        sys.print_exception(e)

if __name__ == "__main__":
    main()