# Spotify Focus Remote

A small physical Spotify remote for a **Raspberry Pi Zero 2 W** with a Seengreat 2.7-inch, 176×264 e-ink HAT. It finds playlists for deep focus, concentration, and focus music, then lets you start playback and pause or resume it from the desk. Audio plays on your phone, computer, or another Spotify device; the Pi is a remote.

## Hardware

| Part | Detail |
|---|---|
| Board | Raspberry Pi Zero 2 W |
| Display | Seengreat 2.7-inch e-ink, 176×264, SPI |
| Controls | Seengreat HAT buttons K1/K2 plus a KY-040-style rotary encoder |

## Use

On startup the device searches Spotify for “deep focus”, “focus music”, and “concentration” playlists and shows up to eight results. Press K1 to move to the next playlist (it wraps to the top), then K2 to start it. On the player screen, K2 toggles play/pause and K1 returns to the playlist list. The player refreshes its status every eight seconds.

| Button | GPIO (BCM) | Playlist list | Player |
|---|---:|---|---|
| K1 | 27 | Next playlist | Return to playlist list |
| K2 | 22 | Start playlist | Play/pause |
| Encoder turn left / up | 16 (CLK), 20 (DT) | Move selection up | Previous track |
| Encoder turn right / down | 16 (CLK), 20 (DT) | Move selection down | Next track |
| Encoder press | 21 (SW) | Select playlist | Play/pause |

### Wiring the rotary encoder

With the Pi powered off, connect the encoder pins to the Pi:

- CLK → BCM GPIO 16 (physical pin 36)
- DT → BCM GPIO 20 (physical pin 38)
- SW → BCM GPIO 21 (physical pin 40)
- GND → Pi GND (for example, physical pin 39)
- `+` / VCC → Pi 3.3V (physical pin 1), **not 5V**

In the playlist list, turning the encoder moves the selection and pressing it starts the highlighted playlist. On the player screen, turning skips tracks and pressing toggles play/pause. If the turn direction is reversed, swap CLK and DT. Use a stacking header or GPIO breakout if the display HAT covers the Pi's pins.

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
