"""PIL renderer for the 176×264 Seengreat/Waveshare e-ink display."""

from enum import Enum, auto
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

from . import config
from .spotify_client import PlaybackState, Playlist

W, H = config.DISPLAY_WIDTH, config.DISPLAY_HEIGHT
PADDING = 8
TITLE_H = 30
ROW_H = 34
ROWS_VISIBLE = (H - TITLE_H) // ROW_H


def _font(size: int, bold: bool = False):
    paths = [
        f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf",
        f"/usr/share/fonts/truetype/liberation/LiberationSans{'-Bold' if bold else ''}.ttf",
    ]
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


FONT_TITLE = _font(16, True)
FONT_BODY = _font(12)
FONT_BOLD = _font(12, True)
FONT_SMALL = _font(10)


def _canvas():
    image = Image.new("1", (W, H), 1)
    return image, ImageDraw.Draw(image)


def _truncate(draw, text: str, font, width: int) -> str:
    while text and draw.textbbox((0, 0), text, font=font)[2] > width:
        text = text[:-1]
    return text if len(text) == len(text) else text.rstrip() + "…"


def _title(draw, title: str, subtitle: str = ""):
    draw.text((PADDING, 4), title, font=FONT_TITLE, fill=0)
    if subtitle:
        draw.text((W - PADDING - draw.textbbox((0, 0), subtitle, font=FONT_SMALL)[2], 10),
                  subtitle, font=FONT_SMALL, fill=0)
    draw.line((PADDING, TITLE_H - 1, W - PADDING, TITLE_H - 1), fill=0)


def _scrollbar(draw, total: int, offset: int):
    if total <= ROWS_VISIBLE:
        return
    top, bottom = TITLE_H + 2, H - 3
    height = bottom - top
    thumb = max(9, height * ROWS_VISIBLE // total)
    y = top + (height - thumb) * offset // max(1, total - ROWS_VISIBLE)
    draw.rectangle((W - 4, y, W - 2, y + thumb), fill=0)


def render_playlists(playlists: list[Playlist], cursor: int, offset: int) -> Image.Image:
    image, draw = _canvas()
    _title(draw, "Focus playlists", "Spotify")
    visible = playlists[offset:offset + ROWS_VISIBLE]
    for row, playlist in enumerate(visible):
        index = offset + row
        y = TITLE_H + row * ROW_H
        if index == cursor:
            draw.polygon(((PADDING, y + 12), (PADDING + 6, y + 16), (PADDING, y + 20)), fill=0)
        label = playlist.name
        while label and draw.textbbox((0, 0), label, font=FONT_BOLD if index == cursor else FONT_BODY)[2] > W - 28:
            label = label[:-1]
        if label != playlist.name:
            label = label.rstrip() + "…"
        draw.text((PADDING + 12, y + 3), label, font=FONT_BOLD if index == cursor else FONT_BODY, fill=0)
        owner = playlist.owner or "Spotify"
        draw.text((PADDING + 12, y + 19), owner[:25], font=FONT_SMALL, fill=0)
    if not playlists:
        draw.text((PADDING, 48), "No playlists found.", font=FONT_BODY, fill=0)
        draw.text((PADDING, 68), "Check your connection", font=FONT_SMALL, fill=0)
        draw.text((PADDING, 82), "Reconnect and restart app.", font=FONT_SMALL, fill=0)
    _scrollbar(draw, len(playlists), offset)
    draw.line((PADDING, H - 17, W - PADDING, H - 17), fill=0)
    draw.text((PADDING, H - 14), "UP/DOWN browse   SELECT play", font=FONT_SMALL, fill=0)
    return image


def render_player(playback: Optional[PlaybackState], playlist_name: str, error: str = "") -> Image.Image:
    image, draw = _canvas()
    playing = playback.is_playing if playback else False
    _title(draw, "NOW PLAYING", "▶" if playing else "Ⅱ")
    if error:
        draw.text((PADDING, 55), "Spotify unavailable", font=FONT_BOLD, fill=0)
        draw.text((PADDING, 76), error[:25], font=FONT_SMALL, fill=0)
    elif playback:
        draw.text((PADDING, 48), "Playing" if playing else "Paused", font=FONT_BOLD, fill=0)
        draw.text((PADDING, 72), playlist_name[:24], font=FONT_SMALL, fill=0)
        name = playback.track_name
        y = 103
        while name:
            piece = name
            while piece and draw.textbbox((0, 0), piece, font=FONT_BODY)[2] > W - 2 * PADDING:
                piece = piece[:-1]
            if not piece:
                break
            remainder = name[len(piece):].lstrip()
            if remainder:
                split = piece.rfind(" ")
                if split > 0:
                    remainder = piece[split + 1:] + " " + remainder
                    piece = piece[:split]
            draw.text((PADDING, y), piece.rstrip(), font=FONT_BODY, fill=0)
            y += 17
            name = remainder
            if y > 171:
                break
        if playback.artist_name:
            draw.text((PADDING, min(y + 2, 185)), playback.artist_name[:25], font=FONT_SMALL, fill=0)
        elapsed = playback.progress_ms // 60000
        total = playback.duration_ms // 60000
        draw.text((PADDING, H - 48), f"{elapsed // 60}:{elapsed % 60:02d} / {total // 60}:{total % 60:02d}", font=FONT_SMALL, fill=0)
        left, right, bar_y = PADDING, W - PADDING, H - 30
        draw.rectangle((left, bar_y, right, bar_y + 4), outline=0)
        if playback.duration_ms:
            fill = int((right - left) * min(1, playback.progress_ms / playback.duration_ms))
            if fill:
                draw.rectangle((left, bar_y, left + fill, bar_y + 4), fill=0)
    else:
        draw.text((PADDING, 70), "No active playback", font=FONT_BODY, fill=0)
        draw.text((PADDING, 92), "SELECT to start or resume", font=FONT_SMALL, fill=0)
    draw.line((PADDING, H - 17, W - PADDING, H - 17), fill=0)
    draw.text((PADDING, H - 14), "SELECT play/pause   BACK list", font=FONT_SMALL, fill=0)
    return image


def render_loading(message: str = "Loading…") -> Image.Image:
    image, draw = _canvas()
    bbox = draw.textbbox((0, 0), message, font=FONT_BODY)
    draw.text(((W - bbox[2]) // 2, (H - (bbox[3] - bbox[1])) // 2), message, font=FONT_BODY, fill=0)
    return image


class Screen(Enum):
    LOADING = auto()
    PLAYLISTS = auto()
    PLAYER = auto()
