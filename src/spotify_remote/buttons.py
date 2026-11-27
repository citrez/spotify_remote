"""
GPIO controls for the Seengreat HAT and a KY-040-style rotary encoder.

The encoder is polled quickly and decoded as a quadrature signal. This avoids
edge-detection issues on newer Raspberry Pi OS kernels.

In mock mode (MOCK_DISPLAY=true) GPIO setup is skipped entirely.
"""

import threading
import time
from queue import Empty, Queue
from typing import Callable

from . import config

# Action constants
NEXT = "NEXT"
SELECT = "SELECT"
UP = "UP"
DOWN = "DOWN"

_PIN_TO_ACTION = {
    config.BTN_NEXT: NEXT,
    config.BTN_SELECT: SELECT,
    config.ENCODER_SW: SELECT,
}

_POLL_INTERVAL = 0.002  # seconds between reads
_DEBOUNCE_READS = 15    # stable LOW reads required to register a press
_QUADRATURE_STEPS = {
    0b0001: 1,
    0b0010: -1,
    0b0100: -1,
    0b0111: 1,
    0b1000: 1,
    0b1011: -1,
    0b1101: -1,
    0b1110: 1,
}


class ButtonHandler:
    def __init__(self, on_action: Callable[[str], None]):
        self._on_action = on_action
        self._running = False
        self._actions: Queue[str] = Queue()
        self._poll_thread = None
        self._dispatch_thread = None

        if config.MOCK_DISPLAY:
            return

        import RPi.GPIO as GPIO

        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        for pin in (*_PIN_TO_ACTION, config.ENCODER_CLK, config.ENCODER_DT):
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

        self._running = True
        self._dispatch_thread = threading.Thread(target=self._dispatch_loop, daemon=True)
        self._poll_thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._dispatch_thread.start()
        self._poll_thread.start()

    def _dispatch_loop(self):
        while self._running or not self._actions.empty():
            try:
                action = self._actions.get(timeout=0.1)
            except Empty:
                continue
            try:
                self._on_action(action)
            except Exception as exc:
                print(f"[buttons] action failed: {exc}")

    def _poll_loop(self):
        import RPi.GPIO as GPIO

        # Track how many consecutive LOW reads each pin has seen
        counts = {pin: 0 for pin in _PIN_TO_ACTION}
        # Track whether the button is currently considered "held"
        held = {pin: False for pin in _PIN_TO_ACTION}
        previous_encoder_state = (GPIO.input(config.ENCODER_CLK) << 1) | GPIO.input(config.ENCODER_DT)
        encoder_steps = 0

        while self._running:
            for pin, action in _PIN_TO_ACTION.items():
                if GPIO.input(pin) == GPIO.LOW:
                    counts[pin] += 1
                    if counts[pin] == _DEBOUNCE_READS and not held[pin]:
                        held[pin] = True
                        self._actions.put(action)
                else:
                    counts[pin] = 0
                    held[pin] = False

            encoder_state = (GPIO.input(config.ENCODER_CLK) << 1) | GPIO.input(config.ENCODER_DT)
            transition = (previous_encoder_state << 2) | encoder_state
            encoder_steps += _QUADRATURE_STEPS.get(transition, 0)
            if encoder_steps >= 4:
                encoder_steps = 0
                self._actions.put(DOWN)
            elif encoder_steps <= -4:
                encoder_steps = 0
                self._actions.put(UP)
            previous_encoder_state = encoder_state
            time.sleep(_POLL_INTERVAL)

    def cleanup(self):
        self._running = False
        if not config.MOCK_DISPLAY:
            import RPi.GPIO as GPIO
            if self._poll_thread:
                self._poll_thread.join()
            if self._dispatch_thread:
                self._dispatch_thread.join()
            GPIO.cleanup()
