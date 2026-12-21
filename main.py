import network
import time
from machine import Pin, TouchPad

import config
from app import App
from clients import Clients
from hardware import Led, TouchCounter
from server import Server

def start_access_point():
    ap = network.WLAN(network.WLAN.IF_AP)
    ap.active(True)
    ap.config(ssid=config.SSID, key=config.PASSWORD,
              security=network.WLAN.SEC_WPA2, max_clients=8)
    while not ap.active():
        time.sleep_ms(100)
    print("Access point", config.SSID, ap.ifconfig()[0])
    return ap

def main():
    led = Led(Pin(config.LED_PIN, Pin.OUT))
    touch = TouchCounter(TouchPad(Pin(config.TOUCH_PIN)),
                         config.TOUCH_THRESHOLD, config.RELEASE_THRESHOLD)
    ap = start_access_point()
    with open("index.html") as file:
        page = file.read()
    server = Server(App(led, touch, Clients(ap, config.ALLOWED_MACS), page))
    last_sample = time.ticks_ms()
    while True:
        server.poll()
        if time.ticks_diff(time.ticks_ms(), last_sample) >= 100:
            last_sample = time.ticks_ms()
            touch.sample()

main()
