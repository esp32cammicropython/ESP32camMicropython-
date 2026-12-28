"""
High-level camera wrapper for ESP32-CAM using cnadler86/micropython-camera-API.

Copyright (C) 2026 ESP32-CAM Suite Contributors
License: GPL-3.0-or-later
"""

import gc
from .log import get_logger

log = get_logger("camera")

# Import the new camera API
try:
    from camera import Camera as NewCamera, FrameSize, PixelFormat, GrabMode
    NEW_API_AVAILABLE = True
except ImportError:
    NEW_API_AVAILABLE = False
    log.critical("New camera API not found. Please flash cnadler86 firmware.")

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
        return 85  # New API default
    old_q = max(1, min(63, int(old_quality)))
    # Map 1 -> 100, 63 -> 0
    new_q = int(100 - ((old_q - 1) / 62.0 * 100))
    return max(0, min(100, new_q))

class CameraError(Exception):
    """Camera operation error."""
    pass

class Camera:
    def __init__(self, board):
        self.board = board
        self._initialized = False
        self._cam = None
        self._quality = 85
        self._frame_size = "SVGA"
    
    def init(self, frame_size=None, quality=None):
        if self._initialized:
            return True
        
        if not NEW_API_AVAILABLE:
            raise CameraError("New camera API not available. Flash cnadler86 firmware.")
        
        log.info("Initializing camera (cnadler86 API)...")
        
        if frame_size:
            self._frame_size = frame_size
        if quality is not None:
            self._quality = map_quality(quality)
        
        try:
            # For AI-Thinker precompiled firmware, no pin args are needed!
            # fb_count=1 is safer for AI-Thinker's 4MB PSRAM to prevent OOM.
            self._cam = NewCamera(
                pixel_format=PixelFormat.JPEG,
                frame_size=FRAME_SIZES.get(self._frame_size, FrameSize.SVGA),
                jpeg_quality=self._quality,
                fb_count=1,
                grab_mode=GrabMode.WHEN_EMPTY
            )
            self._initialized = True
            log.info("Camera initialized successfully")
            return True
        except Exception as e:
            raise CameraError("Camera init failed: %s" % e)

    def deinit(self):
        if not self._initialized:
            return
        log.info("Deinitializing camera...")
        self._cam = None
        self._initialized = False
        gc.collect()

    def capture(self):
        if not self._initialized or self._cam is None:
            raise CameraError("Camera not initialized")
        
        gc.collect()
        try:
            mv = self._cam.capture()
            if mv is None:
                return None
            
            # Convert to bytes and free the camera buffer immediately.
            # This is the recommended pattern to reduce latency and RAM pressure.
            img_bytes = bytes(mv)
            self._cam.free_buffer()
            return img_bytes
        except Exception as e:
            log.error("Capture failed: %s", e)
            return None

    def set_quality(self, quality):
        self._quality = map_quality(quality)
        if self._initialized and self._cam:
            self._cam.quality = self._quality

    def set_frame_size(self, size_name):
        if size_name not in FRAME_SIZES:
            raise ValueError("Unknown frame size: %s" % size_name)
        self._frame_size = size_name
        if self._initialized and self._cam:
            self._cam.reconfigure(frame_size=FRAME_SIZES[size_name])

    def set_hmirror(self, enable):
        if self._initialized and self._cam:
            self._cam.hmirror = bool(enable)

    def set_vflip(self, enable):
        if self._initialized and self._cam:
            self._cam.vflip = bool(enable)
            
    def is_initialized(self):
        return self._initialized and self._cam is not None