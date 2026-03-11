from luma.core.interface.serial import spi
from luma.lcd.device import pcd8544
from PIL import Image, ImageDraw, ImageFont
import time

# SPI connection
serial = spi(port=0, device=0, gpio_DC=24, gpio_RST=25)

# Create device
device = pcd8544(serial)
device.contrast(190)

# Create image
image = Image.new("1", (84, 48))
draw = ImageDraw.Draw(image)

# Draw text
draw.text((10, 10), "HELLO", fill=255)
draw.text((10, 25), "JARVIS", fill=255)

# Show on display
device.display(image)

time.sleep(20)