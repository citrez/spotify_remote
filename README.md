# Spotify Focus Remote

A small physical Spotify remote for a **Raspberry Pi Zero 2 W** with a Seengreat 2.7-inch, 176×264 e-ink HAT. It finds playlists for deep focus, concentration, and focus music, then lets you start playback and pause or resume it from the desk. Audio plays on your phone, computer, or another Spotify device; the Pi is a remote.

## Hardware

| Part | Detail |
|---|---|
| Board | Raspberry Pi Zero 2 W |
| Display | Seengreat 2.7-inch e-ink, 176×264, SPI |
| Controls | Four external momentary buttons |

## Use

On startup the device searches Spotify for “deep focus”, “focus music”, and “concentration” playlists and shows up to eight results. Use Up/Down to browse and Select to start the highlighted playlist. On the player screen, Up/Down skip tracks, Select toggles play/pause, and Back returns to the playlist list. The player refreshes its status every eight seconds.

| Button | GPIO (BCM) | Physical pin | Playlist list | Player |
|---|---:|---:|---|---|
| Up | 5 | 29 | Move selection up | Previous track |
| Down | 6 | 31 | Move selection down | Next track |
| Select | 16 | 36 | Start playlist | Play/pause |
| Back | 20 | 38 | — | Return to playlist list |

### Wiring the buttons

Use four normally-open momentary push buttons. With the Pi powered off, wire each button between its GPIO and a shared ground:

- Up: GPIO 5 (physical pin 29) to GND.
- Down: GPIO 6 (physical pin 31) to GND.
- Select: GPIO 16 (physical pin 36) to GND.
- Back: GPIO 20 (physical pin 38) to GND.

For example, connect all four buttons' ground sides to physical pin 39. The app enables internal pull-ups, so no extra resistors are needed. Do not connect button GPIOs to 3.3V or 5V. Use a stacking header or GPIO breakout if the display HAT covers the Pi's pins.

Start Spotify on a phone, computer, or speaker at least once so it appears as an available playback device. Spotify account and API availability can affect playlist search and playback.

## Setup

Create an app in the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard). Add `http://127.0.0.1:8888/callback` as a redirect URI. Copy `.env.example` to `.env` and add the app credentials:

```dotenv
SPOTIFY_CLIENT_ID=your_client_id_here
SPOTIFY_CLIENT_SECRET=your_client_secret_here
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
MOCK_DISPLAY=false
```

Install Raspberry Pi OS (64-bit recommended) on the Pi Zero 2 W, enable SPI, connect the display HAT, then install the repository and all dependencies with the included installer:

```bash
sudo apt update
sudo apt install -y git
git clone https://github.com/citrez/spotify_remote.git
cd spotify_remote
bash scripts/install_pi.sh

# Check the display before configuring Spotify
source .venv/bin/activate
python scripts/check_display.py

# Configure Spotify after the display check
cp .env.example .env
nano .env
spotify-remote
```

The installer uses Raspberry Pi OS packages for GPIO, SPI, and Pillow, then installs the Spotify application dependencies in `.venv`. If you already made a virtual environment without system packages, move it aside before rerunning the installer: `mv .venv .venv.backup`.

At first run Spotipy prints an authorization URL. Open it on another device, authorize the app, then paste the complete redirect URL back into the terminal. Credentials are cached in `~/.spotify_remote_cache`.

## Development without the HAT

Use `MOCK_DISPLAY=true` to save the current screen to `preview.png` without opening GPIO/SPI hardware. Install the base package, then run:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
MOCK_DISPLAY=true spotify-remote
```

The current view is overwritten at `preview.png` as the app updates. GPIO buttons are disabled in mock mode.
