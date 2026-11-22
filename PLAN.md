# Spotify Focus Remote

## Goal

A four-button Spotify remote for Raspberry Pi Zero 2 W. The e-ink screen lists Spotify playlists returned by focus, deep-focus, and concentration searches. SELECT starts a playlist, then toggles pause/resume on the player screen. BACK returns to the playlist list. Playback is on another Spotify Connect device.

## Hardware

- Raspberry Pi Zero 2 W
- Seengreat/Waveshare-compatible 2.7-inch 176×264 SPI e-ink HAT
- Four buttons on BCM GPIO 5, 6, 13, and 19

## Runtime flow

```text
START → PLAYLISTS --SELECT--> PLAYER
            ↑                   │
            └────── BACK ────────┘
```

The application uses Spotify Web API search and playback control, Spotipy OAuth, Pillow for display rendering, `rpi-lgpio`'s RPi.GPIO-compatible API for the buttons, and spidev for display communication.

## Configuration

`SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, and optionally `SPOTIFY_REDIRECT_URI` are read from `.env`. OAuth scopes are `playlist-read-private`, `user-read-playback-state`, and `user-modify-playback-state`. Tokens are stored at `~/.spotify_remote_cache` unless `SPOTIFY_CACHE_PATH` is set.

`MOCK_DISPLAY=true` disables GPIO/SPI initialization and writes the current display image to `preview.png` for desktop development.
