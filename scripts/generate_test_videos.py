#!/usr/bin/env python3
"""Generate synthetic videos with audio to test media playback (needs ffmpeg).

Writes under MEDIA_FILES_DIR (default: .dev-media in the repository root).
Existing files are never overwritten.
"""

import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = Path(os.environ.get("MEDIA_FILES_DIR") or ROOT / ".dev-media") / "videos" / "seed"

# (file name, video source, tone frequency in Hz)
VIDEOS = [
    ("seed-video-1.mp4", "testsrc=size=1280x720:rate=30", 440),
    ("seed-video-2.mp4", "testsrc2=size=720x1280:rate=30", 554),
    ("seed-video-3.mp4", "smptebars=size=640x640:rate=30", 659),
]


def main() -> None:
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg not found in PATH.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for name, source, frequency in VIDEOS:
        target = OUTPUT_DIR / name
        if target.exists():
            print(f"skip {name}: already exists")
            continue
        subprocess.run(
            [
                "ffmpeg", "-loglevel", "error",
                "-f", "lavfi", "-i", source,
                "-f", "lavfi", "-i", f"sine=frequency={frequency}",
                "-t", "10",
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                "-movflags", "+faststart",
                str(target),
            ],
            check=True,
        )
        print(f"created {target}")


if __name__ == "__main__":
    main()
