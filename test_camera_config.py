"""
Test different ways to configure the camera after construction.
"""

print("=== Testing Camera Configuration Methods ===\n")

from acamera import Camera, FrameSize, PixelFormat, GrabMode

# Test 1: No args, then set properties
print("Test 1: Camera() + property assignment")
try:
    cam = Camera()
    cam.pixel_format = PixelFormat.JPEG
    cam.frame_size = FrameSize.QVGA
    cam.jpeg_quality = 85
    cam.fb_count = 1
    cam.grab_mode = GrabMode.WHEN_EMPTY
    print("  ✓ SUCCESS - Properties set")
    del cam
except Exception as e:
    print(f"  ✗ FAILED: {e}")

print()

# Test 2: No args, then reconfigure
print("Test 2: Camera() + reconfigure()")
try:
    cam = Camera()
    cam.reconfigure(
        pixel_format=PixelFormat.JPEG,
        frame_size=FrameSize.QVGA,
        jpeg_quality=85,
        fb_count=1,
        grab_mode=GrabMode.WHEN_EMPTY
    )
    print("  ✓ SUCCESS - reconfigure() worked")
    del cam
except Exception as e:
    print(f"  ✗ FAILED: {e}")

print()

# Test 3: No args, then reconfigure with one arg at a time
print("Test 3: Camera() + reconfigure() one arg at a time")
try:
    cam = Camera()
    cam.reconfigure(pixel_format=PixelFormat.JPEG)
    cam.reconfigure(frame_size=FrameSize.QVGA)
    cam.reconfigure(jpeg_quality=85)
    print("  ✓ SUCCESS - Multiple reconfigure() calls worked")
    del cam
except Exception as e:
    print(f"  ✗ FAILED: {e}")

print()

# Test 4: Constructor with init=False, then properties
print("Test 4: Camera(init=False) + properties")
try:
    cam = Camera(init=False)
    cam.pixel_format = PixelFormat.JPEG
    cam.frame_size = FrameSize.QVGA
    cam.jpeg_quality = 85
    cam.init()
    print("  ✓ SUCCESS - init=False + properties + init() worked")
    del cam
except Exception as e:
    print(f"  ✗ FAILED: {e}")

print("\n=== Diagnostic Complete ===")