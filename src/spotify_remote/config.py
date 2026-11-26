import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SPOTIFY_CLIENT_ID = os.environ["SPOTIFY_CLIENT_ID"]
SPOTIFY_CLIENT_SECRET = os.environ["SPOTIFY_CLIENT_SECRET"]
SPOTIFY_REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")

CACHE_PATH = Path(os.getenv("SPOTIFY_CACHE_PATH", str(Path.home() / ".spotify_remote_cache")))

# Seengreat 2.7" display — 176x264 portrait
DISPLAY_WIDTH = 176
DISPLAY_HEIGHT = 264

# GPIO pin numbers (BCM) for the Seengreat 2.7" HAT's two onboard buttons
BTN_NEXT = 27  # K1
BTN_SELECT = 22  # K2

# External playback buttons
BTN_TRACK_PREVIOUS = 16
BTN_TRACK_NEXT = 20

# Display mock mode: set to True when developing off the Pi
MOCK_DISPLAY = os.getenv("MOCK_DISPLAY", "false").lower() == "true"
