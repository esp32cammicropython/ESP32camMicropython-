"""
SD Card Manager for ESP32-CAM.
Uses a module-level Singleton pattern to prevent hardware initialization collisions
when multiple parts of the app (e.g., video_app and httpd_async) access the SD card.
"""

import os
import time
import gc
from .log import get_logger

log = get_logger("sd")

# Module-level Singleton state
_is_mounted = False
_sd_instance = None
_MOUNT_POINT = "/sd"
_GALLERY_DIR = "/sd/captures"

def _ensure_mounted():
    """Internal function to guarantee the SD card is mounted safely."""
    global _is_mounted, _sd_instance
    
    if _is_mounted:
        # Double-check that the OS still sees the mount point
        try:
            os.listdir(_MOUNT_POINT)
            return True
        except OSError:
            # It was unmounted or corrupted; reset state and try again
            _is_mounted = False
            _sd_instance = None

    log.info("Mounting SD card hardware...")
    gc.collect()
    
    try:
        import machine
        # AI-Thinker uses HSPI (Slot 2)
        _sd_instance = machine.SDCard(slot=2, width=1, sck=14, mosi=15, miso=2, cs=13, freq=20000000)
        os.mount(_sd_instance, _MOUNT_POINT)
        _is_mounted = True
        log.info("✅ SD card mounted at %s", _MOUNT_POINT)
    except Exception as e:
        log.warning("HSPI mount failed (%s), trying default...", e)
        try:
            _sd_instance = machine.SDCard()
            os.mount(_sd_instance, _MOUNT_POINT)
            _is_mounted = True
            log.info("✅ SD card mounted at %s (default)", _MOUNT_POINT)
        except Exception as e2:
            log.error("❌ Failed to mount SD card: %s", e2)
            return False

    # Ensure gallery directory exists
    if _is_mounted:
        try:
            os.mkdir(_GALLERY_DIR)
            log.info("✅ Gallery directory ready at %s", _GALLERY_DIR)
        except OSError:
            pass  # Already exists, which is fine
            
    return _is_mounted


class SDManager:
    """Public API wrapper around the Singleton state."""
    
    def __init__(self, mount_point="/sd", gallery_dir="/sd/captures"):
        # We intentionally ignore passed arguments to enforce global consistency
        # across the entire application, preventing path mismatches.
        pass

    def mount(self):
        return _ensure_mounted()

    def unmount(self):
        global _is_mounted, _sd_instance
        if not _is_mounted:
            return
        try:
            os.umount(_MOUNT_POINT)
            _is_mounted = False
            _sd_instance = None
            log.info("SD card unmounted")
        except Exception as e:
            log.error("Failed to unmount SD card: %s", e)

    def list_images(self, limit=50):
        if not _ensure_mounted():
            return []
        try:
            files = os.listdir(_GALLERY_DIR)
            # Explicitly check for .mjpeg alongside .jpg and .jpeg
            valid_files = [
                f for f in files 
                if f.lower().endswith('.jpg') or f.lower().endswith('.jpeg') or f.lower().endswith('.mjpeg')
            ]
            valid_files.sort(reverse=True)
            return valid_files[:limit]
        except OSError as e:
            log.error("Failed to list gallery files: %s", e)
            return []

    def save_image(self, jpeg_data, prefix="capture"):
        if not _ensure_mounted():
            return None
        try:
            t = time.localtime()
            timestamp = "%04d%02d%02d-%02d%02d%02d" % (t[0], t[1], t[2], t[3], t[4], t[5])
            filename = f"{prefix}_{timestamp}.jpg"
            filepath = _GALLERY_DIR + "/" + filename
            
            with open(filepath, "wb") as f:
                f.write(jpeg_data)
            log.info("✅ Saved %s (%d bytes)", filename, len(jpeg_data))
            return filename
        except OSError as e:
            log.error("❌ Failed to save image to SD: %s", e)
            return None

    def get_image_path(self, filename):
        return _GALLERY_DIR + "/" + filename

    def get_free_space(self):
        if not _is_mounted: return 0
        try:
            stat = os.statvfs(_MOUNT_POINT)
            return stat[0] * stat[3]
        except Exception:
            return 0

    def get_total_space(self):
        if not _is_mounted: return 0
        try:
            stat = os.statvfs(_MOUNT_POINT)
            return stat[0] * stat[2]
        except Exception:
            return 0