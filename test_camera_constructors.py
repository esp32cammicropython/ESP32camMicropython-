"""
Async camera wrapper for ESP32-CAM using cnadler86/micropython-camera-API.

Provides non-blocking camera capture using uasyncio.

Copyright (C) 2026 ESP32-CAM Suite Contributors
License: GPL-3.0-or-later
"""

import gc
import uasyncio as asyncio
from .log import get_logger

log = get_logger("camera_async")

# Import the async camera API
try:
    from acamera import Camera as AsyncCamera, FrameSize, PixelFormat, GrabMode
    ASYNC_AVAILABLE = True
except ImportError:
    ASYNC_AVAILABLE = False
    log.critical("Async camera API not found. Please flash cnadler86 firmware.")

# Frame size mapping (string -> new FrameSize enum)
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
    """
    Map old lemariva quality (1-63, lower=better) to new cnadler86 quality (0-100, higher=better).
    """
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
    Async camera interface using acamera module.
    
    Usage:
        cam = AsyncCamera(board)
        await cam.init()
        jpeg = await cam.capture()
        cam.deinit()
    """
    
    def __init__(self, board):
        self.board = board
        self._initialized = False
        self._cam = None
        self._quality = 85
        self._frame_size = "SVGA"
    
    async def init(self, frame_size=None, quality=None):
        """
        Initialize the camera hardware asynchronously.
        
        Args:
            frame_size: Frame size name (e.g., "SVGA") or None for default
            quality: JPEG quality 0-100 (higher = better) or None for default
        
        Returns:
            True if successful
        
        Raises:
            AsyncCameraError: If initialization fails
        """
        if self._initialized:
            log.warning("Camera already initialized")
            return True
        
        if not ASYNC_AVAILABLE:
            raise AsyncCameraError("Async camera API not available. Flash cnadler86 firmware.")
        
        log.info("Initializing async camera...")
        
        if frame_size:
            self._frame_size = frame_size
        if quality is not None:
            self._quality = map_quality(quality)
        
        try:
            # Pass ALL configuration at construction time using keyword args
            # This avoids reconfigure() signature issues
            self._cam = AsyncCamera(
                pixel_format=PixelFormat.JPEG,
                frame_size=FRAME_SIZES.get(self._frame_size, FrameSize.SVGA),
                jpeg_quality=self._quality,
                fb_count=1,
                grab_mode=GrabMode.WHEN_EMPTY
            )
            
            self._initialized = True
            log.info("Async camera initialized successfully")
            return True
        except Exception as e:
            raise AsyncCameraError("Async camera init failed: %s" % e)
    
    def deinit(self):
        """Deinitialize the camera and release resources."""
        if not self._initialized:
            return
        
        log.info("Deinitializing async camera...")
        self._cam = None
        self._initialized = False
        gc.collect()
    
    async def capture(self):
        """
        Capture a single frame asynchronously (non-blocking).
        
        Returns:
            JPEG bytes or None if capture failed
        """
        if not self._initialized or self._cam is None:
            raise AsyncCameraError("Camera not initialized")
        
        gc.collect()
        
        try:
            # Non-blocking capture using async API
            mv = await self._cam.acapture()
            if mv is None:
                log.warning("Async capture returned None")
                return None
            
            # Convert to bytes and free the camera buffer immediately
            img_bytes = bytes(mv)
            self._cam.free_buffer()
            
            log.debug("Async captured %d bytes", len(img_bytes))
            return img_bytes
        
        except Exception as e:
            log.error("Async capture failed: %s", e)
            return None
    
    async def set_quality(self, quality):
        """Set JPEG quality asynchronously."""
        self._quality = map_quality(quality)
        if self._initialized and self._cam:
            self._cam.quality = self._quality
    
    async def set_frame_size(self, size_name):
        """Set frame size asynchronously."""
        if size_name not in FRAME_SIZES:
            raise ValueError("Unknown frame size: %s" % size_name)
        self._frame_size = size_name
        if self._initialized and self._cam:
            # Use property assignment instead of reconfigure
            self._cam.frame_size = FRAME_SIZES[size_name]
    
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