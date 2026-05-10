# Every video I made in the last 2 years
Art installation video screener — Windows

## Prerequisites

1. **Python 3.10+** — download from python.org  
   - During install, check **"Add Python to PATH"**
2. **VLC media player (64-bit)** — download from videolan.org  
   - Must be 64-bit if your Python is 64-bit (it almost certainly is)

## Setup

1. Install Python dependencies:
   ```
   pip install python-vlc
   ```

2. Put all your video files in the `videos/` folder next to `screener.py`  
   Supported formats: `.mp4` `.mkv` `.avi` `.mov` `.wmv` `.flv` `.webm` `.m4v`

3. Double-click `start.bat` to launch

## Controls

| Action | Key |
|---|---|
| Skip to next video | Space, ← or → |
| Quit (admin only) | Type `quitnow` and press Enter |

Nothing appears on screen when typing the quit code — just type it and press Enter.

## Behavior

- Videos play in a random order, looping forever
- 1.5 second black screen between videos
- 0.5 second black screen after skipping
- Screen never sleeps or dims while running

## Troubleshooting

**"VLC Not Found" error** — Reinstall VLC, make sure it's 64-bit, and restart.

**Black screen, no video** — Check that the `videos/` folder exists and contains video files.

**Window won't close** — That's intentional. Type `quitnow` + Enter to exit.
