"""用 FFmpeg 编码选区画面并保存成片。"""
import os
import subprocess
import tempfile
import threading
from datetime import datetime
from pathlib import Path

from gi.repository import GLib
from screencast import AreaStream


class Capture:
    def __init__(self, rect, fmt, fps, progress, finished):
        _, _, w, h = rect
        folder = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_VIDEOS)
        folder = Path(folder or Path.home() / "Videos") / "Framecap"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        suffix = "." + fmt.lower()
        self.path = folder / (stamp + suffix)
        serial = 1
        while self.path.exists():
            serial += 1
            self.path = folder / f"{stamp}_{serial}{suffix}"

        if fmt == "GIF":
            fps = 10
            output = ["-filter_threads", "1", "-vf",
                      "split[a][b];[a]palettegen=stats_mode=single[p];"
                      "[b][p]paletteuse=new=1:dither=bayer", "-loop", "0"]
        else:
            output = ["-c:v", "libx264", "-preset", "veryfast", "-tune", "zerolatency",
                      "-crf", "20", "-pix_fmt", "yuv420p"]
        fd, name = tempfile.mkstemp(prefix=".framecap-", suffix=suffix, dir=folder)
        os.close(fd)
        self.temp = Path(name)
        command = [
            "/usr/bin/ffmpeg", "-hide_banner", "-loglevel", "error", "-nostats",
            "-stats_period", "0.1", "-progress", "pipe:1", "-y",
            "-f", "rawvideo", "-pixel_format", "bgr0", "-framerate", str(fps),
            "-video_size", f"{w}x{h}", "-i", "pipe:0",
            "-an", *output, name,
        ]
        try:
            self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            stderr=subprocess.STDOUT, text=True)
        except OSError:
            self.temp.unlink(missing_ok=True)
            raise
        self.source = AreaStream(rect, fps, self.process.stdin)
        threading.Thread(target=self._watch, args=(progress, finished)).start()

    def stop(self):
        self.source.stop()

    def _watch(self, progress, finished):
        frames, seconds = 0, -1
        error = ""
        for line in self.process.stdout:
            key, sep, value = line.strip().partition("=")
            if key == "frame":
                frames = int(value)
            elif key == "out_time_us" and frames and value != "N/A":
                elapsed = max(0, int(value) // 1_000_000)
                if elapsed != seconds:
                    seconds = elapsed
                    GLib.idle_add(progress, seconds)
            elif not sep and key:
                error = key
        GLib.idle_add(self._finish, finished, self.process.wait(), frames, error)

    def _finish(self, finished, status, frames, error):
        self.source.close()
        if status == 0 and frames and not self.source.error:
            try:
                self.temp.rename(self.path)
            except OSError as exc:
                error = str(exc)
            else:
                finished(self.path, "")
                return
        self.temp.unlink(missing_ok=True)
        finished(None, self.source.error or error or "未采集到画面")
