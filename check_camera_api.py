"""
Check what camera APIs are available in the firmware.
"""

print("=== Camera API Diagnostic ===\n")

# Check sync camera module
try:
    from camera import Camera as SyncCamera, FrameSize, PixelFormat, GrabMode
    print("✓ Sync 'camera' module available")
    print(f"  - FrameSize: {dir(FrameSize)}")
    print(f"  - PixelFormat: {dir(PixelFormat)}")
    print(f"  - GrabMode: {dir(GrabMode)}")
    
    # Check constructor signature
    import inspect
    try:
        sig = inspect.signature(SyncCamera.__init__)
        print(f"  - SyncCamera.__init__ signature: {sig}")
    except:
        print("  - Could not get signature (inspect not available)")
    
except ImportError as e:
    print(f"✗ Sync 'camera' module NOT available: {e}")

print()

# Check async camera module
try:
    from acamera import Camera as AsyncCamera
    print("✓ Async 'acamera' module available")
    
    # Check constructor signature
    import inspect
    try:
        sig = inspect.signature(AsyncCamera.__init__)
        print(f"  - AsyncCamera.__init__ signature: {sig}")
    except:
        print("  - Could not get signature (inspect not available)")
    
    # Try to see what methods are available
    print(f"  - Available methods: {[m for m in dir(AsyncCamera) if not m.startswith('_')]}")
    
except ImportError as e:
    print(f"✗ Async 'acamera' module NOT available: {e}")

print()
print("=== Diagnostic Complete ===")