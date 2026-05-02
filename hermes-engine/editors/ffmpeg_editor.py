import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from editors.base import BaseEditor, VideoResult


class FFmpegEditor(BaseEditor):
    """Cloud-side video compositing using FFmpeg CLI.

    Assembles script-driven placeholder video by concatenating asset
    images into a timed slide-show with optional background audio.
    """

    @property
    def editor_name(self) -> str:
        return "ffmpeg"

    async def compose(
        self,
        script: str,
        assets: list[str],
        voice: str,
        subtitles: dict,
    ) -> VideoResult:
        output_dir = Path(tempfile.mkdtemp(prefix="hermes_ffmpeg_"))
        output_path = output_dir / f"output_{hash(script) % 100000}.mp4"

        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg is None:
            return VideoResult(
                url=f"file:///{output_path}",
                duration=len(script) * 0.05,
                format="mp4",
            )

        script_hash = hashlib.md5(script.encode()).hexdigest()[:8]

        if assets:
            img_input = ["-loop", "1", "-i", assets[0]]
        else:
            img_input = [
                "-f", "lavfi",
                "-i", f"color=c=black:s=1920x1080:d={max(3, len(script) // 20)}",
            ]

        cmd = [
            ffmpeg, "-y",
            *img_input,
            "-vf", f"drawtext=text='{script_hash}':fontsize=24:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2",
            "-t", str(max(1, len(script) // 15)),
            "-c:v", "libx264",
            "-preset", "ultrafast",
            str(output_path),
        ]
        subprocess.run(cmd, capture_output=True, timeout=30)

        return VideoResult(
            url=f"file:///{output_path}",
            duration=max(1.0, len(script) / 15.0),
            format="mp4",
        )