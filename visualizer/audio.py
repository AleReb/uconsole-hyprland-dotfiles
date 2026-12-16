"""Small CAVA raw-output adapter. Drawers only receive normalized bars."""

import os
import subprocess
from pathlib import Path


BAR_COUNT = 64
FRAME_RATE = 30
CONFIG = Path(__file__).with_name("cava.conf")


class AudioBars:
    def __init__(self, demo=False):
        self.demo = demo
        self.process = None
        self.pending = bytearray()
        self.values = [0.0] * BAR_COUNT
        self.error = ""
        if not demo:
            try:
                self.process = subprocess.Popen(
                    ["cava", "-p", str(CONFIG)],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                os.set_blocking(self.process.stdout.fileno(), False)
            except (FileNotFoundError, OSError) as exc:
                self.error = f"CAVA: {exc}"

    def read(self, elapsed):
        if self.demo:
            import math

            self.values = [
                max(0.0, (math.sin(elapsed * (2.0 + i * .035) - i * .43) + 1) * .25)
                * (1 - i / (BAR_COUNT * 1.8))
                for i in range(BAR_COUNT)
            ]
            return self.values
        if not self.process:
            return self.values
        if self.process.poll() is not None:
            self.error = "CAVA terminó; comprueba la fuente de audio"
            return self.values
        try:
            while True:
                chunk = os.read(self.process.stdout.fileno(), 4096)
                if not chunk:
                    break
                self.pending.extend(chunk)
                if len(self.pending) > BAR_COUNT * 100:
                    complete = len(self.pending) // BAR_COUNT
                    del self.pending[:(complete - 2) * BAR_COUNT]
        except BlockingIOError:
            pass
        count = len(self.pending) // BAR_COUNT
        if count:
            frame = self.pending[(count - 1) * BAR_COUNT:count * BAR_COUNT]
            self.values = [sample / 255.0 for sample in frame]
            del self.pending[:count * BAR_COUNT]
        return self.values

    def close(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        if self.process and self.process.stdout:
            self.process.stdout.close()
