"""Spotify API wrapper for focus playlists and playback control."""

from dataclasses import dataclass
from typing import Optional

import spotipy
from spotipy.oauth2 import SpotifyOAuth

from . import config

SCOPES = ["playlist-read-private", "user-read-playback-state", "user-modify-playback-state"]


class NoActiveDeviceError(Exception):
    """Raised when Spotify has no available playback device."""


@dataclass
class Playlist:
    id: str
    name: str
    owner: str

    @property
    def uri(self) -> str:
        return f"spotify:playlist:{self.id}"


@dataclass
class PlaybackState:
    is_playing: bool
    track_name: str
    artist_name: str
    playlist_name: str
    progress_ms: int
    duration_ms: int


class SpotifyClient:
    def __init__(self):
        auth = SpotifyOAuth(
            client_id=config.SPOTIFY_CLIENT_ID,
            client_secret=config.SPOTIFY_CLIENT_SECRET,
            redirect_uri=config.SPOTIFY_REDIRECT_URI,
            scope=" ".join(SCOPES),
            cache_path=str(config.CACHE_PATH),
            open_browser=False,
        )
        self._sp = spotipy.Spotify(auth_manager=auth)

    def get_focus_playlists(self, limit: int = 8) -> list[Playlist]:
        """Search Spotify for popular playlists suited to focused work."""
        found: dict[str, Playlist] = {}
        # Search separately so results include both ambient and lyric-free options.
        for query in ("deep focus", "focus music", "concentration"):
            result = self._sp.search(q=query, type="playlist", limit=10)
            for item in result.get("playlists", {}).get("items", []) or []:
                if not item or not item.get("id"):
                    continue
                name = item.get("name", "Focus playlist")
                owner = (item.get("owner") or {}).get("display_name", "Spotify")
                found.setdefault(item["id"], Playlist(item["id"], name, owner))
                if len(found) >= limit:
                    self._known_playlists = list(found.values())
                    return self._known_playlists
        self._known_playlists = list(found.values())
        return self._known_playlists

    def play_playlist(self, playlist: Playlist) -> None:
        devices = self._sp.devices().get("devices", [])
        if not devices:
            raise NoActiveDeviceError()
        active = next((device for device in devices if device.get("is_active")), None)
        kwargs = {"context_uri": playlist.uri}
        if not active:
            kwargs["device_id"] = devices[0]["id"]
        self._sp.start_playback(**kwargs)

    def toggle_playback(self) -> None:
        state = self._sp.current_playback()
        if state and state.get("is_playing"):
            self._sp.pause_playback()
            return
        devices = self._sp.devices().get("devices", [])
        if not devices:
            raise NoActiveDeviceError()
        active = next((device for device in devices if device.get("is_active")), None)
        if active:
            self._sp.start_playback()
        else:
            self._sp.start_playback(device_id=devices[0]["id"])

    def previous_track(self) -> None:
        self._sp.previous_track()

    def next_track(self) -> None:
        self._sp.next_track()

    def get_playback_state(self) -> Optional[PlaybackState]:
        state = self._sp.current_playback()
        if not state or not state.get("item"):
            return None
        item = state["item"]
        context = state.get("context") or {}
        context_uri = context.get("uri", "")
        playlist_name = "Focus session"
        if context_uri.startswith("spotify:playlist:"):
            playlist_id = context_uri.rsplit(":", 1)[-1]
            for playlist in getattr(self, "_known_playlists", []):
                if playlist.id == playlist_id:
                    playlist_name = playlist.name
                    break
        return PlaybackState(
            is_playing=bool(state.get("is_playing")),
            track_name=item.get("name", ""),
            artist_name=", ".join(a.get("name", "") for a in item.get("artists", [])),
            playlist_name=playlist_name,
            progress_ms=state.get("progress_ms") or 0,
            duration_ms=item.get("duration_ms") or 0,
        )
