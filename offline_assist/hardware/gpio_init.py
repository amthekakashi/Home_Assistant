import RPi.GPIO as GPIO
import config

def init_all_gpio():
    GPIO.setwarnings(False)
    GPIO.setmode(GPIO.BCM)
    # Display pins
    GPIO.setup(config.DISPLAY_DC,  GPIO.OUT)
    GPIO.setup(config.DISPLAY_RST, GPIO.OUT)
    GPIO.output(config.DISPLAY_RST, GPIO.HIGH)
    GPIO.output(config.DISPLAY_DC,  GPIO.LOW)
    # Relay pins (HIGH = relay OFF, active LOW module)
    GPIO.setup(config.PIN_RELAY_LIGHT, GPIO.OUT, initial=GPIO.HIGH)
    GPIO.setup(config.PIN_RELAY_FAN,   GPIO.OUT, initial=GPIO.HIGH)
    GPIO.setup(config.PIN_RELAY_3,     GPIO.OUT, initial=GPIO.HIGH)
    GPIO.setup(config.PIN_RELAY_4,     GPIO.OUT, initial=GPIO.HIGH)
    # Touch pin
    GPIO.setup(config.PIN_TOUCH, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
