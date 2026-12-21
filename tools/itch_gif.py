"""Create small looping GIF previews for itch.io devlogs."""

import subprocess
import tempfile
from pathlib import Path

MAX_BYTES = 2_950_000


def convert_video(source: Path, destination: Path, max_bytes: int = MAX_BYTES) -> None:
    """Fit a short preview to the upload limit without enlarging the source."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Reduce resolution and frame rate before shortening the preview.
    attempts = ((640, 15, 12), (480, 12, 12), (360, 10, 12),
                (320, 8, 8), (240, 8, 6), (160, 6, 4))
    with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
        candidate = Path(directory) / "preview.gif"
        for size, fps, seconds in attempts:
            scale = f"scale=w='min({size},iw)':h='min({size},ih)':force_original_aspect_ratio=decrease:flags=lanczos"
            filters = (f"[0:v]trim=duration={seconds},setpts=PTS-STARTPTS,fps={fps},{scale},split[a][b];"
                       "[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a")
            subprocess.run([
                "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                "-filter_complex_threads", "1", "-i", str(source), "-filter_complex", filters,
                "-an", "-loop", "0", str(candidate),
            ], check=True, timeout=120)
            if 0 < candidate.stat().st_size <= max_bytes:
                candidate.replace(destination)
                return
    raise RuntimeError(f"Could not fit a GIF preview within {max_bytes} bytes: {source.name}")
