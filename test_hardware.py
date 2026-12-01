from rgbmatrix import RGBMatrix, RGBMatrixOptions
from PIL import Image, ImageDraw
import time

options = RGBMatrixOptions()
options.rows = 64
options.cols = 64
options.chain_length = 1
options.parallel = 1
options.hardware_mapping = "adafruit-hat"
options.gpio_slowdown = 4
options.disable_hardware_pulsing = True

matrix = RGBMatrix(options=options)

image = Image.new("RGB", (64, 64))
draw = ImageDraw.Draw(image)

# Red background
draw.rectangle((0, 0, 63, 63), fill=(255, 0, 0))

# Green square
draw.rectangle((16, 16, 47, 47), fill=(0, 255, 0))

# Blue center
draw.rectangle((24, 24, 39, 39), fill=(0, 0, 255))

try:
    matrix.SetImage(image)
    print("Matrix test running. Press Ctrl+C to stop.")
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    matrix.Clear()
    print("Matrix cleared.")
