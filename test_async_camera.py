"""
Simple test script for async camera capture.

Tests the AsyncCamera wrapper to verify non-blocking capture works.

Copyright (C) 2026 ESP32-CAM Suite Contributors
License: GPL-3.0-or-later
"""

import uasyncio as asyncio
import gc
import time
from esp32cam.board import Board
from esp32cam.camera_async import AsyncCamera

async def test_async_capture():
    """Test async camera capture."""
    print("=== Async Camera Test ===")
    print()
    
    board = Board("ai_thinker")
    cam = AsyncCamera(board)
    
    # Initialize camera
    print("Initializing async camera...")
    try:
        await cam.init(frame_size="QVGA", quality=85)
        print("✓ Camera initialized successfully")
    except Exception as e:
        print(f"✗ Camera init failed: {e}")
        return
    
    # Capture 5 frames
    print()
    print("Capturing 5 frames asynchronously...")
    for i in range(5):
        gc.collect()
        start = time.ticks_ms()
        
        jpeg = await cam.capture()
        
        elapsed = time.ticks_diff(time.ticks_ms(), start)
        
        if jpeg:
            print(f"  Frame {i+1}: {len(jpeg)} bytes in {elapsed}ms")
        else:
            print(f"  Frame {i+1}: FAILED in {elapsed}ms")
        
        # Small delay between captures
        await asyncio.sleep(0.5)
    
    # Test concurrent operations
    print()
    print("Testing concurrent capture + sleep...")
    
    async def background_task():
        for i in range(3):
            print(f"  Background task iteration {i+1}")
            await asyncio.sleep(1)
    
    async def capture_task():
        for i in range(3):
            jpeg = await cam.capture()
            if jpeg:
                print(f"  Capture {i+1}: {len(jpeg)} bytes")
            await asyncio.sleep(1.5)
    
    # Run both tasks concurrently
    await asyncio.gather(
        background_task(),
        capture_task()
    )
    
    print()
    print("✓ Async camera test completed successfully!")
    print()
    
    # Cleanup
    cam.deinit()
    print("Camera deinitialized")

def main():
    """Run the async test."""
    try:
        asyncio.run(test_async_capture())
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
    except Exception as e:
        print(f"\nTest failed with error: {e}")
        import sys
        sys.print_exception(e)

if __name__ == "__main__":
    main()