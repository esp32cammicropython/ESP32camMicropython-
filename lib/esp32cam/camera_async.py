"""
Async camera wrapper using sync camera module with uasyncio.

Provides async interface by wrapping sync operations with yield points.

Copyright (C) 2026 ESP32-CAM Suite Contributors bkup
License: GPL-3.0-or-later
"""

import gc
import uasyncio as asyncio
from .log import get_logger

log = get_logger("camera_async")

# Import sync camera (we know this works)
try:
    from camera import Camera as SyncCamera, FrameSize, PixelFormat, GrabMode
    SYNC_AVAILABLE = True
except ImportError:
    SYNC_AVAILABLE = False
    log.critical("Camera module not found. Please flash cnadler86 firmware.")

# Frame size mapping
FRAME_SIZES = {
    "QQVGA": FrameSize.QQVGA,
    "QCIF": FrameSize.QCIF,
    "HQVGA": FrameSize.HQVGA,
    "QVGA": FrameSize.QVGA,
    "CIF": FrameSize.CIF,
    "HVGA": FrameSize.HVGA,
    "VGA": FrameSize.VGA,
    "SVGA": FrameSize.SVGA,
    "XGA": FrameSize.XGA,
    "SXGA": FrameSize.SXGA,
    "UXGA": FrameSize.UXGA,
    "HD": FrameSize.HD,
    "FHD": FrameSize.FHD,
}

def map_quality(old_quality):
    """Map old quality (1-63) to new quality (0-100)."""
    if old_quality is None:
        return 85
    old_q = max(1, min(63, int(old_quality)))
    new_q = int(100 - ((old_q - 1) / 62.0 * 100))
    return max(0, min(100, new_q))

class AsyncCameraError(Exception):
    """Async camera operation error."""
    pass

class AsyncCamera:
    """
    Async camera interface using sync camera with async wrapper.
    
    This provides an async interface (await cam.capture()) even though
    the underlying camera module is synchronous. The async wrapper
    yields control before and after capture operations.
    """
    
    def __init__(self, board):
        self.board = board
        self._initialized = False
        self._cam = None
        self._quality = 85
        self._frame_size = "SVGA"
    
    async def init(self, frame_size=None, quality=None):
        """Initialize camera asynchronously."""
        if self._initialized:
            log.warning("Camera already initialized")
            return True
        
        if not SYNC_AVAILABLE:
            raise AsyncCameraError("Camera module not available. Flash cnadler86 firmware.")
        
        log.info("Initializing async camera (sync wrapper)...")
        
        if frame_size:
            self._frame_size = frame_size
        if quality is not None:
            self._quality = map_quality(quality)
        
        try:
            # Yield control before initialization
            await asyncio.sleep(0)
            
            # Use the SAME pattern as the working sync wrapper - keyword args!
            self._cam = SyncCamera(
                pixel_format=PixelFormat.JPEG,
                frame_size=FRAME_SIZES.get(self._frame_size, FrameSize.SVGA),
                jpeg_quality=self._quality,
                fb_count=1,
                grab_mode=GrabMode.WHEN_EMPTY
            )
            
            # Yield control after initialization
            await asyncio.sleep(0)
            
            self._initialized = True
            log.info("Async camera initialized successfully")
            return True
        except Exception as e:
            raise AsyncCameraError("Async camera init failed: %s" % e)
    
    def deinit(self):
        """Deinitialize camera."""
        if not self._initialized:
            return
        
        log.info("Deinitializing async camera...")
        self._cam = None
        self._initialized = False
        gc.collect()
    
    async def capture(self):
        """
        Capture a frame asynchronously.
        
        Uses sync camera.capture() but yields control before and after
        to allow other async tasks to run.
        """
        if not self._initialized or self._cam is None:
            raise AsyncCameraError("Camera not initialized")
        
        gc.collect()
        
        try:
            # Yield control before capture
            await asyncio.sleep(0)
            
            # Sync capture
            mv = self._cam.capture()
            
            # Yield control after capture
            await asyncio.sleep(0)
            
            if mv is None:
                log.warning("Capture returned None")
                return None
            
            # Convert to bytes and free buffer
            img_bytes = bytes(mv)
            self._cam.free_buffer()
            
            log.debug("Async captured %d bytes", len(img_bytes))
            return img_bytes
        
        except Exception as e:
            log.error("Async capture failed: %s", e)
            return None
    
    async def set_quality(self, quality):
        """Set JPEG quality."""
        self._quality = map_quality(quality)
        if self._initialized and self._cam:
            self._cam.jpeg_quality = self._quality
    
    async def set_frame_size(self, size_name):
        """Set frame size."""
        if size_name not in FRAME_SIZES:
            raise ValueError("Unknown frame size: %s" % size_name)
        self._frame_size = size_name
        if self._initialized and self._cam:
            self._cam.reconfigure(frame_size=FRAME_SIZES[size_name])
    
    async def set_hmirror(self, enable):
        """Enable/disable horizontal mirror."""
        if self._initialized and self._cam:
            self._cam.hmirror = bool(enable)
    
    async def set_vflip(self, enable):
        """Enable/disable vertical flip."""
        if self._initialized and self._cam:
            self._cam.vflip = bool(enable)
    
    def is_initialized(self):
        """Check if camera is initialized."""
        return self._initialized and self._cam is not None
