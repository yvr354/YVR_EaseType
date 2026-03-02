"""
win_input.py — Reliable cross-app keyboard injection
"""

import time
from pynput.keyboard import Controller, Key

keyboard = Controller()

def send_backspaces(count: int):
    """Delete `count` characters using pynput."""
    for _ in range(count):
        keyboard.press(Key.backspace)
        keyboard.release(Key.backspace)
        time.sleep(0.005)  # slight delay to prevent OS dropping events

def send_string(text: str):
    """Type a string out character by character."""
    # Split by newlines just in case
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if line:
            keyboard.type(line)
        if i < len(lines) - 1:
            keyboard.press(Key.enter)
            keyboard.release(Key.enter)
        time.sleep(0.01)

