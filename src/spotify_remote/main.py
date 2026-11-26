"""Focus-first Spotify remote for Raspberry Pi Zero 2 W."""

import signal
import threading
import time
from dataclasses import dataclass, field
from typing import Optional

from spotipy.exceptions import SpotifyException

from .buttons import NEXT, SELECT, TRACK_NEXT, TRACK_PREVIOUS, ButtonHandler
from .display import Display
from .spotify_client import NoActiveDeviceError, PlaybackState, Playlist, SpotifyClient
from .ui import ROWS_VISIBLE, Screen, render_loading, render_player, render_playlists

REFRESH_SECONDS = 8


@dataclass
class AppState:
    screen: Screen = Screen.LOADING
    playlists: list[Playlist] = field(default_factory=list)
    cursor: int = 0
    scroll_offset: int = 0
    selected_playlist: Optional[Playlist] = None
    playback: Optional[PlaybackState] = None
    error: str = ""


class App:
    def __init__(self):
        self._state = AppState()
        self._display = Display()
        self._spotify = SpotifyClient()
        self._lock = threading.RLock()
        self._running = True
        self._player_timer: Optional[threading.Timer] = None

    def _render(self):
        state = self._state
        if state.screen == Screen.LOADING:
            image = render_loading(state.error or "Finding focus playlists…")
        elif state.screen == Screen.PLAYLISTS:
            image = render_playlists(state.playlists, state.cursor, state.scroll_offset)
        else:
            image = render_player(state.playback,
                                  state.selected_playlist.name if state.selected_playlist else "Focus session",
                                  state.error)
        self._display.render(image)

    def on_action(self, action: str):
        with self._lock:
            s = self._state
            if s.screen == Screen.LOADING:
                return
            if s.screen == Screen.PLAYLISTS:
                if action == NEXT and s.playlists:
                    s.cursor = (s.cursor + 1) % len(s.playlists)
                    if s.cursor < s.scroll_offset:
                        s.scroll_offset = s.cursor
                    elif s.cursor >= s.scroll_offset + ROWS_VISIBLE:
                        s.scroll_offset = s.cursor - ROWS_VISIBLE + 1
                    self._render()
                elif action in (TRACK_PREVIOUS, TRACK_NEXT) and s.playlists:
                    direction = -1 if action == TRACK_PREVIOUS else 1
                    s.cursor = max(0, min(len(s.playlists) - 1, s.cursor + direction))
                    if s.cursor < s.scroll_offset:
                        s.scroll_offset = s.cursor
                    elif s.cursor >= s.scroll_offset + ROWS_VISIBLE:
                        s.scroll_offset = s.cursor - ROWS_VISIBLE + 1
                    self._render()
                elif action == SELECT and s.playlists:
                    s.selected_playlist = s.playlists[s.cursor]
                    self._start_playlist(s.selected_playlist)
            elif s.screen == Screen.PLAYER:
                if action == NEXT:
                    self._cancel_refresh()
                    s.screen = Screen.PLAYLISTS
                    s.error = ""
                    self._render()
                elif action == SELECT:
                    self._toggle()
                elif action == TRACK_PREVIOUS:
                    self._skip_track(forward=False)
                elif action == TRACK_NEXT:
                    self._skip_track(forward=True)

    def _skip_track(self, *, forward: bool):
        self._cancel_refresh()
        self._state.error = ""
        self._render()

        def skip():
            try:
                if forward:
                    self._spotify.next_track()
                else:
                    self._spotify.previous_track()
                time.sleep(0.7)
                playback = self._spotify.get_playback_state()
                error = "" if playback else "No active playback"
            except Exception as exc:
                playback, error = self._state.playback, type(exc).__name__
            with self._lock:
                if self._state.screen != Screen.PLAYER:
                    return
                self._state.playback = playback
                self._state.error = error
                self._render()
            self._schedule_refresh()

        threading.Thread(target=skip, daemon=True).start()

    def _start_playlist(self, playlist: Playlist):
        self._state.screen = Screen.LOADING
        self._state.error = "Starting playlist…"
        self._render()

        def start():
            try:
                self._spotify.play_playlist(playlist)
                time.sleep(1)
                playback = self._spotify.get_playback_state()
                error = "" if playback else "Playback has not started yet"
            except NoActiveDeviceError:
                playback, error = None, "Open Spotify on a device"
            except SpotifyException as exc:
                playback, error = None, str(exc).split("\n", 1)[0][:30]
            except Exception as exc:
                playback, error = None, type(exc).__name__
            with self._lock:
                self._state.playback = playback
                self._state.error = error
                self._state.screen = Screen.PLAYER
                self._render()
            self._schedule_refresh()

        threading.Thread(target=start, daemon=True).start()

    def _toggle(self):
        self._cancel_refresh()
        self._state.error = ""
        self._render()

        def toggle():
            try:
                self._spotify.toggle_playback()
                time.sleep(0.7)
                playback = self._spotify.get_playback_state()
                error = "" if playback else "No active playback"
            except NoActiveDeviceError:
                playback, error = None, "Open Spotify on a device"
            except Exception as exc:
                playback, error = self._state.playback, type(exc).__name__
            with self._lock:
                if self._state.screen != Screen.PLAYER:
                    return
                self._state.playback = playback
                self._state.error = error
                self._render()
            self._schedule_refresh()

        threading.Thread(target=toggle, daemon=True).start()

    def _refresh(self):
        try:
            playback = self._spotify.get_playback_state()
            error = "" if playback else ""
        except Exception as exc:
            playback, error = None, type(exc).__name__
        with self._lock:
            if self._state.screen != Screen.PLAYER:
                return
            self._state.playback = playback
            self._state.error = error
            self._render()
        self._schedule_refresh()

    def _schedule_refresh(self):
        self._cancel_refresh()
        if self._running and self._state.screen == Screen.PLAYER:
            self._player_timer = threading.Timer(REFRESH_SECONDS, self._refresh)
            self._player_timer.daemon = True
            self._player_timer.start()

    def _cancel_refresh(self):
        if self._player_timer:
            self._player_timer.cancel()
            self._player_timer = None

    def run(self):
        buttons = ButtonHandler(on_action=self.on_action)

        def shutdown(_sig, _frame):
            self._running = False

        signal.signal(signal.SIGINT, shutdown)
        signal.signal(signal.SIGTERM, shutdown)
        self._render()

        def load():
            try:
                playlists = self._spotify.get_focus_playlists()
                error = "" if playlists else "No focus playlists found"
            except Exception as exc:
                playlists, error = [], type(exc).__name__
            with self._lock:
                self._state.playlists = playlists
                self._state.error = error
                self._state.screen = Screen.PLAYLISTS
                self._render()

        threading.Thread(target=load, daemon=True).start()
        try:
            while self._running:
                time.sleep(0.5)
        finally:
            self._cancel_refresh()
            self._display.sleep()
            buttons.cleanup()


def main():
    App().run()
