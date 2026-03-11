from luma.core.interface.serial import spi
from luma.lcd.device import pcd8544
from PIL import Image
import config
from logger import get_logger

log = get_logger(__name__)
_device = None

def get_device():
    global _device
    if _device is None:
        log.info("[DISPLAY] Initialising Nokia 5110 RST=BCM%d DC=BCM%d SPI=%d:%d",
                 config.DISPLAY_RST, config.DISPLAY_DC,
                 config.DISPLAY_SPI_PORT, config.DISPLAY_SPI_DEVICE)
        try:
            serial = spi(
                port=config.DISPLAY_SPI_PORT,
                device=config.DISPLAY_SPI_DEVICE,
                gpio_DC=config.DISPLAY_DC,
                gpio_RST=config.DISPLAY_RST,
            )
            _device = pcd8544(serial)
            _device.contrast(190)
            img = Image.new("1", (_device.width, _device.height), 0)
            _device.display(img)
            log.info("[DISPLAY] OK — %dx%d cleared", _device.width, _device.height)
        except Exception as e:
            log.error("[DISPLAY] Init failed: %s", e)
            raise
    return _device
