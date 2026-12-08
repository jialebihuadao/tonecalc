"""资源读取：开发期与打包后共用一套代码。

两级查找：
1. 真实文件——开发期、onedir 产物；
2. importlib.resources——onefile / app.zip 里没有真实路径时。

音频数据全部以 bytes 形式取出，交给 pygame 用 BytesIO 解析，
因此不要求 wav 一定躺在磁盘上。
"""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path

PKG_NAME = "tonecalc"
PKG_DIR = Path(__file__).resolve().parent


def read_res_bytes(relative: str) -> bytes:
    """读 res/ 下的资源，返回 bytes。relative 形如 'res/wav/n1.wav'。"""
    candidate = PKG_DIR / relative
    try:
        if candidate.is_file():
            return candidate.read_bytes()
    except OSError:
        pass
    return (files(PKG_NAME) / relative).read_bytes()


def load_note_samples(note_files: dict[str, str]) -> dict[str, bytes]:
    """按 {按键: 文件名} 批量取出音频 bytes。单个失败只跳过该键。"""
    samples: dict[str, bytes] = {}
    for key, filename in note_files.items():
        try:
            samples[key] = read_res_bytes(f"res/wav/{filename}")
        except Exception:
            samples[key] = b""
    return samples