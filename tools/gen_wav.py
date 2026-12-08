"""一次性生成 13 个短 wav（44100Hz / 16bit / 单声道）。

只在开发机跑一次，产物已提交到 tonecalc/res/wav/，运行时不参与打包逻辑。

音色：基频 + 2/3/4.1 次泛音叠加 + 指数衰减包络（马林巴 / 卡林巴质感），
不是纯正弦；末尾 30ms 淡出，避免播放爆音。
"""

from __future__ import annotations

import math
import struct
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tonecalc.keymap import NOTE_FILE, NOTE_FREQ  # noqa: E402

SR = 44100
DURATION = 0.62
PEAK = 0.70            # 约 -3 dBFS
FADE_OUT = 0.03        # 末尾淡出秒数
ATTACK = 0.004         # 起始爬升，抑制 click
PARTIALS = ((1.0, 1.00), (2.0, 0.40), (3.0, 0.20), (4.1, 0.09))


def render(freq: float) -> list[float]:
    n = int(SR * DURATION)
    attack_n = max(1, int(SR * ATTACK))
    fade_n = max(1, int(SR * FADE_OUT))
    out = [0.0] * n
    for i in range(n):
        t = i / SR
        amp = 0.0
        for mult, gain in PARTIALS:
            # 高次泛音衰减更快，模拟敲击乐器的明亮起音 + 快速收敛
            amp += gain * math.sin(2.0 * math.pi * freq * mult * t) * math.exp(-1.9 * mult * t)
        amp *= math.exp(-2.6 * t)
        if i < attack_n:
            amp *= i / attack_n
        if i >= n - fade_n:
            amp *= (n - i) / fade_n
        out[i] = amp
    return out


def normalize(samples: list[float]) -> list[int]:
    peak = max(abs(s) for s in samples) or 1.0
    scale = PEAK / peak
    return [max(-32768, min(32767, int(round(s * scale * 32767)))) for s in samples]


def write_wav(path: Path, samples: list[int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(struct.pack("<%dh" % len(samples), *samples))


def main() -> None:
    out_dir = ROOT / "tonecalc" / "res" / "wav"
    for key, filename in NOTE_FILE.items():
        freq = NOTE_FREQ[key]
        samples = normalize(render(freq))
        target = out_dir / filename
        write_wav(target, samples)
        print(f"{key:>2} -> {filename:<12} {freq:>7.2f}Hz  {target.stat().st_size:>7} bytes")
    print(f"done: {len(NOTE_FILE)} files in {out_dir}")


if __name__ == "__main__":
    main()