"""按键 → 音符 → 音频文件的映射表。

这是唯一的扩展入口：想加音符（例如全键盘拓展 q/w/e），
只需在 NOTE_FREQ 与 NOTE_FILE 各加一条，再往 res/wav/ 里放对应文件，
UI 与键盘分发会自动跟随，不需要改 app.py。
"""

from __future__ import annotations

# 音高（Hz）。按 1→2→…→0→+→-→= 的顺序逐级升高，C 大调自然音阶。
NOTE_FREQ: dict[str, float] = {
    "1": 261.63,   # C4
    "2": 293.66,   # D4
    "3": 329.63,   # E4
    "4": 349.23,   # F4
    "5": 392.00,   # G4
    "6": 440.00,   # A4
    "7": 493.88,   # B4
    "8": 523.25,   # C5
    "9": 587.33,   # D5
    "0": 659.25,   # E5
    "+": 698.46,   # F5
    "-": 783.99,   # G5
    "*": 880.00,   # A5（v1.4 新增，补在 G5 与 C6 之间，音阶不断层）
    "/": 987.77,   # B5（v1.4 新增）
    "=": 1046.50,  # C6，确认音收在高八度主音
}

# 按键 → res/wav/ 下的文件名
NOTE_FILE: dict[str, str] = {
    "1": "n1.wav",
    "2": "n2.wav",
    "3": "n3.wav",
    "4": "n4.wav",
    "5": "n5.wav",
    "6": "n6.wav",
    "7": "n7.wav",
    "8": "n8.wav",
    "9": "n9.wav",
    "0": "n0.wav",
    "+": "n_plus.wav",
    "-": "n_minus.wav",
    "*": "n_mul.wav",
    "/": "n_div.wav",
    "=": "n_eq.wav",
}

# 会发声的按键集合（其余按键静默：. C ⌫）
AUDIO_KEYS: tuple[str, ...] = tuple(NOTE_FILE.keys())


def is_audio_key(key: str) -> bool:
    """该按键是否绑定了音频。"""
    return key in NOTE_FILE