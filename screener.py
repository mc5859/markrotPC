#!/usr/bin/env python3
"""
Every video I made in the last 2 years — art installation screener (Windows)
"""

import tkinter as tk
import random
import ctypes
import sys
from pathlib import Path

try:
    import vlc
except OSError:
    import tkinter.messagebox as mb
    root = tk.Tk()
    root.withdraw()
    mb.showerror(
        "VLC Not Found",
        "VLC media player is not installed or could not be found.\n\n"
        "Please install 64-bit VLC from videolan.org and try again."
    )
    sys.exit(1)

# ── Constants ──────────────────────────────────────────────────────────────────
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v"}
BREAK_DURATION   = 1500   # ms between natural video transitions
SKIP_DURATION    = 500    # ms after user-triggered skip
QUIT_CODE        = "quitnow"
VIDEOS_FOLDER    = Path("videos")

# Windows API constants for preventing sleep
ES_CONTINUOUS       = 0x80000000
ES_SYSTEM_REQUIRED  = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002


class VideoScreener:
    STATE_PLAYING  = "playing"
    STATE_BREAK    = "break"
    STATE_SKIP     = "skip"
    STATE_QUITTING = "quitting"

    def __init__(self):
        self.state        = self.STATE_BREAK
        self.playlist     = []
        self.index        = 0
        self._quit_buffer = ""
        self._after_id    = None

        self._prevent_sleep()
        self._build_window()
        self._build_vlc()
        self._load_playlist()

    # ── Setup ──────────────────────────────────────────────────────────────────

    def _prevent_sleep(self):
        ctypes.windll.kernel32.SetThreadExecutionState(
            ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
        )

    def _build_window(self):
        self.root = tk.Tk()
        self.root.configure(bg="black")
        self.root.title("Screener")

        # Full kiosk mode
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.root.overrideredirect(True)

        # Block close button
        self.root.protocol("WM_DELETE_WINDOW", lambda: None)

        # Frame where VLC will render
        self.frame = tk.Frame(self.root, bg="black", bd=0, highlightthickness=0)
        self.frame.pack(fill=tk.BOTH, expand=True)

        # Must realize the window before reading HWND
        self.root.update()

        # Keyboard
        self.root.bind("<Key>", self._on_key)
        self.root.bind("<FocusOut>", self._reclaim_focus)

        # VLC end-of-media arrives on a background thread; route it through
        # tkinter's event queue so we handle it on the main thread
        self.root.bind("<<VideoEnded>>", lambda e: self._handle_video_ended())

        # Grab all input at the OS level — prevents Alt+Tab etc.
        self.root.grab_set()
        self.root.focus_force()

    def _build_vlc(self):
        self._vlc_instance = vlc.Instance(
            "--no-video-title-show",
            "--quiet",
            "--no-xlib",
        )
        self._player = self._vlc_instance.media_player_new()

        # Embed into the tkinter frame
        hwnd = self.frame.winfo_id()
        self._player.set_hwnd(hwnd)

        # Wire up end-of-media
        em = self._player.event_manager()
        em.event_attach(vlc.EventType.MediaPlayerEndReached, self._on_end_reached)

    def _load_playlist(self):
        if not VIDEOS_FOLDER.exists():
            VIDEOS_FOLDER.mkdir()

        files = [
            f for f in VIDEOS_FOLDER.iterdir()
            if f.is_file() and f.suffix.lower() in VIDEO_EXTENSIONS
        ]

        if not files:
            self.root.grab_release()
            import tkinter.messagebox as mb
            mb.showerror(
                "No Videos Found",
                f'No video files found in the "{VIDEOS_FOLDER}" folder.\n\n'
                "Add video files and restart the program."
            )
            self._do_quit()
            return

        random.shuffle(files)
        self.playlist = files
        self.index    = 0

    # ── Playback state machine ─────────────────────────────────────────────────

    def _play_current(self):
        if self.state == self.STATE_QUITTING:
            return
        self.state = self.STATE_PLAYING
        media = self._vlc_instance.media_new(str(self.playlist[self.index]))
        self._player.set_media(media)
        self._player.play()

    def _on_end_reached(self, event):
        # Called on VLC's internal thread — do NOT touch tkinter here
        self.root.event_generate("<<VideoEnded>>", when="tail")

    def _handle_video_ended(self):
        # Guard against stale events that arrive after a skip
        if self.state != self.STATE_PLAYING:
            return
        self.state = self.STATE_BREAK
        self._player.stop()
        self._advance_index()
        self._after_id = self.root.after(BREAK_DURATION, self._play_current)

    def _skip(self):
        if self.state not in (self.STATE_PLAYING, self.STATE_BREAK):
            return
        self.state = self.STATE_SKIP
        # Cancel any pending break timer
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        self._player.stop()
        self._advance_index()
        self._after_id = self.root.after(SKIP_DURATION, self._play_current)

    def _advance_index(self):
        self.index += 1
        if self.index >= len(self.playlist):
            random.shuffle(self.playlist)
            self.index = 0

    # ── Input handling ─────────────────────────────────────────────────────────

    def _on_key(self, event):
        key = event.keysym

        if self.state != self.STATE_QUITTING:
            if key in ("space", "Left", "Right"):
                self._skip()
                return "break"

        # Build admin quit buffer from printable characters
        if len(event.char) == 1 and event.char.isprintable():
            self._quit_buffer += event.char
            # Keep buffer bounded to avoid unbounded growth
            max_len = len(QUIT_CODE) + 5
            if len(self._quit_buffer) > max_len:
                self._quit_buffer = self._quit_buffer[-max_len:]

        elif key in ("Return", "KP_Enter"):
            if self._quit_buffer.endswith(QUIT_CODE):
                self._do_quit()
            self._quit_buffer = ""

        # Consume every keystroke — nothing escapes to the OS
        return "break"

    def _reclaim_focus(self, event=None):
        if self.state == self.STATE_QUITTING:
            return
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.focus_force()

    # ── Quit ───────────────────────────────────────────────────────────────────

    def _do_quit(self):
        self.state = self.STATE_QUITTING
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
        self._player.stop()
        # Restore normal execution state
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
        self.root.grab_release()
        self.root.destroy()

    # ── Entry point ────────────────────────────────────────────────────────────

    def run(self):
        # Short delay lets the window fully render before VLC starts
        self.root.after(200, self._play_current)
        self.root.mainloop()


if __name__ == "__main__":
    app = VideoScreener()
    app.run()
