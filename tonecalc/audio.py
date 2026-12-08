"""pygame.mixer 封装：44100Hz / 16bit / 单声道 / buffer=256，启动一次性预载。

设计原则：音频是「附加功能」，任何异常都只落到 error 字段，
绝不向计算器逻辑抛异常。所以这里所有对外方法都不 raise。
"""

from __future__ import annotations

import io
import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

SAMPLE_RATE = 44100
BUFFER = 256


class AudioEngine:
    """单音播放器。不做和弦：新音会掐断上一个音。"""

    def __init__(self) -> None:
        self._pygame = None
        self._sounds: dict[str, object] = {}
        self._channel = None
        self._ready = False
        self._error = ""

    # ---------- 状态 ----------
    @property
    def ready(self) -> bool:
        return self._ready

    @property
    def error(self) -> str:
        return self._error

    @property
    def sample_count(self) -> int:
        return len(self._sounds)

    # ---------- 生命周期 ----------
    def init(self, samples: dict[str, bytes]) -> bool:
        """一次性预载：把每个按键的 wav bytes 变成 Sound 对象存字典。"""
        try:
            import pygame  # 延迟导入：pygame 缺失也不影响计算器启动

            pygame.mixer.init(
                frequency=SAMPLE_RATE,
                size=-16,
                channels=1,
                buffer=BUFFER,
            )
            sounds: dict[str, object] = {}
            for key, data in samples.items():
                if not data:
                    continue
                try:
                    sounds[key] = pygame.mixer.Sound(file=io.BytesIO(data))
                except Exception:
                    # 单个音频坏掉不影响其它音
                    continue
            if not sounds:
                raise RuntimeError("没有可用的音频资源")
            self._pygame = pygame
            self._sounds = sounds
            self._ready = True
            self._error = ""
            return True
        except Exception as exc:  # noqa: BLE001 —— 音频问题绝不外抛
            self._ready = False
            self._error = str(exc) or exc.__class__.__name__
            self._sounds = {}
            return False

    def play(self, key: str) -> bool:
        """播放一个音；未就绪 / 未绑定 / 出错都安全返回 False。"""
        if not self._ready:
            return False
        sound = self._sounds.get(key)
        if sound is None:
            return False
        try:
            if self._channel is not None:
                try:
                    self._channel.stop()
                except Exception:
                    pass
            self._channel = sound.play()
            return True
        except Exception:  # noqa: BLE001
            return False

    def stop(self) -> None:
        if not self._ready:
            return
        try:
            if self._channel is not None:
                self._channel.stop()
        except Exception:
            pass

    def close(self) -> None:
        try:
            if self._pygame is not None:
                self._pygame.mixer.stop()
                self._pygame.mixer.quit()
        except Exception:
            pass
        self._ready = False
        self._channel = None
        self._sounds = {}