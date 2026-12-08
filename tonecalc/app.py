"""UI 组装、状态机与事件分发。

设计约定：
- 所有输入（界面按钮 / 物理键盘）都汇到 on_key(token) 一个入口，行为绝对一致；
- 发声只是 on_key 的副作用，音频异常不影响计算；
- 音符绑定只在 keymap.NOTE_FILE 里查，未绑定的键（* / . C ⌫）静默。
"""

from __future__ import annotations

import os

import flet as ft

from . import calculator as calc
from . import theme as T
from .audio import AudioEngine
from .keymap import NOTE_FILE
from .paths import load_note_samples

# 排查键盘映射用：设置环境变量 TONECALC_DEBUG_KEYS=1 时，把每次按键写入 keys.log
_DEBUG_KEYS = os.environ.get("TONECALC_DEBUG_KEYS") == "1"
_DEBUG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "keys.log")

# 主键盘上按住 Shift 才出现的符号：+ 是 shift+=，* 是 shift+8
_SHIFT_MAP = {"=": "+", "8": "*", "5": "%", "9": "(", "0": ")", "7": "&"}

# 具名键 → 计算器 token（数字小键盘与主键盘都覆盖）
_NAMED_TOKEN = {
    "Enter": "=",
    "NumpadEnter": "=",
    "Equal": "=",
    "=": "=",  # 主键盘直接敲 = 就是求值
    "Add": "+",
    "Subtract": "-",
    "Multiply": "*",
    "Divide": "/",
    "Plus": "+",
    "Minus": "-",
    "Slash": "/",
    "Star": "*",
    "Decimal": ".",
    "Period": ".",
    "NumpadDecimal": ".",
    "Backspace": "⌫",
    "Escape": "C",
}

_ALLOWED_TOKENS = set("0123456789+-*/.")

# 数字小键盘：不同客户端可能给 "Numpad1" / "Numpad 1" / "NumpadAdd" 这类名字
_NUMPAD_TAIL = {
    "Enter": "=",
    "Equal": "=",
    "Add": "+",
    "Subtract": "-",
    "Multiply": "*",
    "Divide": "/",
    "Decimal": ".",
    "Comma": ".",
    ".": ".",
}


def resolve_key_token(key: str, shift: bool) -> str | None:
    """把 Flet 的 KeyboardEvent(key, shift) 还原成计算器 token。"""
    if not key:
        return None  # 单独按 Shift/Ctrl 会收到空字符串
    key = key.strip()

    # 小键盘：先剥掉 Numpad 前缀再判定
    if key.lower().startswith("numpad") and len(key) > 6:
        tail = key[6:].replace(" ", "")
        if tail.isdigit():
            return tail
        return _NUMPAD_TAIL.get(tail)

    if shift:
        mapped = _SHIFT_MAP.get(key)
        if mapped:
            return mapped if mapped in _ALLOWED_TOKENS else None
        if key.isdigit():
            return None  # Shift+数字 出的是符号，不该当数字用
        return _NAMED_TOKEN.get(key)
    if key in _NAMED_TOKEN:
        return _NAMED_TOKEN[key]
    if key in _ALLOWED_TOKENS:
        return key
    return None


def _shade(hex_color: str, factor: float = 0.94) -> str:
    """把 #RRGGBB 轻微压暗，用于悬停反馈。"""
    raw = hex_color.lstrip("#")
    r, g, b = (int(raw[i : i + 2], 16) for i in (0, 2, 4))
    return "#{:02X}{:02X}{:02X}".format(int(r * factor), int(g * factor), int(b * factor))


class ToneCalcApp:
    """音乐计算器主界面。"""

    def __init__(self, page: ft.Page) -> None:
        self.page = page

        # 状态机
        self.expr = ""              # 当前表达式
        self.error_text = ""        # 非空即显示 Error
        self.just_evaluated = False # 刚按过 =（此时输入数字应开始新表达式）
        self.music_on = True        # 音乐开关

        self.audio = AudioEngine()

        self._configure_window()
        self._build_ui()
        self._bootstrap_audio()
        self._sync_display()
        self._sync_music_ui()

        page.on_keyboard_event = self.on_keyboard_event
        page.on_close = self.on_close
        page.update()

    # ------------------------------------------------------------------ 窗口
    def _configure_window(self) -> None:
        self.page.title = "tonecalc"
        self.page.bgcolor = T.PAGE_BG
        self.page.padding = 0
        self.page.window.width = T.WIN_W
        self.page.window.height = T.WIN_H
        self.page.window.resizable = False

    # -------------------------------------------------------------------- UI
    def _key(
        self,
        label: str,
        token: str,
        bg: str,
        fg: str,
        *,
        height: float = T.KEY_H,
        width: float | None = None,
        expand: int | None = None,
        font_size: int = 20,
    ) -> ft.Container:
        """一个马卡龙按键。"""
        box = ft.Container(
            content=ft.Text(
                value=label,
                size=font_size,
                color=fg,
                weight=ft.FontWeight.W_500,
                text_align=ft.TextAlign.CENTER,
            ),
            bgcolor=bg,
            border=ft.Border.all(1, T.KEY_BORDER) if bg == T.KEY_BG else None,
            border_radius=ft.BorderRadius.all(T.KEY_RADIUS),
            alignment=ft.Alignment.CENTER,
            height=height,
            on_click=lambda e, t=token: self.on_key(t),
            on_hover=self._hover_handler(bg),
            ink=True,
        )
        if width is not None:
            box.width = width
        if expand is not None:
            box.expand = expand
        return box

    def _hover_handler(self, base_bg: str):
        hover_bg = _shade(base_bg)

        def handler(e: ft.Event) -> None:
            e.control.bgcolor = hover_bg if e.data == "true" else base_bg
            e.control.update()

        return handler

    def _build_ui(self) -> None:
        # 显示面板
        self.display_text = ft.Text(
            value="0",
            size=T.DISPLAY_FONT,
            color=T.DISPLAY_FG,
            weight=ft.FontWeight.W_500,
            text_align=ft.TextAlign.RIGHT,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
            expand=True,
        )
        display_panel = ft.Container(
            content=ft.Row(controls=[self.display_text], spacing=0),
            bgcolor=T.DISPLAY_BG,
            border_radius=ft.BorderRadius.all(T.DISPLAY_RADIUS),
            padding=ft.Padding.symmetric(horizontal=16, vertical=12),
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        )

        # 音乐开关：药丸轨道 + 圆滑块（v1.5 改成图二那种开关），右侧浅色文字显示当前模式
        self.music_thumb = ft.Container(
            width=T.SWITCH_H - 6,
            height=T.SWITCH_H - 6,
            bgcolor=T.SWITCH_ON_THUMB,
            border_radius=ft.BorderRadius.all((T.SWITCH_H - 6) / 2),
        )
        self.music_switch = ft.Container(
            content=self.music_thumb,
            width=T.SWITCH_W,
            height=T.SWITCH_H,
            bgcolor=T.SWITCH_ON_TRACK,
            border_radius=ft.BorderRadius.all(T.SWITCH_H / 2),
            padding=ft.Padding.all(3),
            alignment=ft.Alignment.CENTER_RIGHT,
            on_click=self.toggle_music,
            ink=True,
        )
        self.music_state = ft.Text(
            value="音乐", size=12, color=T.MUSIC_OFF_FG, weight=ft.FontWeight.W_500
        )
        music_row = ft.Row(
            controls=[self.music_switch, self.music_state],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        # 数字区：3 列 5 行
        def num(label: str, expand: int = 1) -> ft.Container:
            return self._key(label, label, T.KEY_BG, T.KEY_FG, expand=expand)

        left_rows = [
            ft.Row(
                controls=[
                    self._key("C", "C", T.CLEAR_BG, T.CLEAR_FG, expand=1),
                    self._key("←", "⌫", T.BACK_BG, T.BACK_FG, expand=1),
                    self._key("÷", "/", T.OP_BG, T.OP_FG, expand=1),
                ],
                spacing=T.GAP,
            ),
            ft.Row(controls=[num("7"), num("8"), num("9")], spacing=T.GAP),
            ft.Row(controls=[num("4"), num("5"), num("6")], spacing=T.GAP),
            ft.Row(controls=[num("1"), num("2"), num("3")], spacing=T.GAP),
            ft.Row(
                controls=[num("0", expand=2), num(".", expand=1)],
                spacing=T.GAP,
            ),
        ]
        left = ft.Column(controls=left_rows, spacing=T.GAP, width=T.LEFT_W)

        # 运算符区：1 列，＝ 竖跨两行
        right = ft.Column(
            controls=[
                self._key("×", "*", T.OP_BG, T.OP_FG, width=T.RIGHT_W),
                self._key("-", "-", T.OP_BG, T.OP_FG, width=T.RIGHT_W),
                self._key("+", "+", T.OP_BG, T.OP_FG, width=T.RIGHT_W),
                self._key("=", "=", T.EQ_BG, T.EQ_FG, width=T.RIGHT_W,
                          height=T.EQ_H, font_size=22),
            ],
            spacing=T.GAP,
            width=T.RIGHT_W,
        )

        grid = ft.Row(
            controls=[left, right],
            spacing=T.GAP,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )

        # 预留区：后续小精灵动画 / 乐谱面板
        # v1.3：两个占位块（顶部彩点、底部乐谱面板）已按需求移除，
        # 窗口只保留「显示面板 + 音乐开关 + 键位网格」，视觉上就是一个计算器。

        # v1.3：不再套卡片 + 阴影，内容直接铺满窗口，四周无米色留白
        root = ft.Container(
            content=ft.Column(
                controls=[display_panel, music_row, grid],
                spacing=14,
            ),
            bgcolor=T.CARD_BG,
            padding=ft.Padding.all(T.CARD_PAD),
            expand=True,
        )
        self.page.add(root)

    # ------------------------------------------------------------------ 音频
    def _bootstrap_audio(self) -> None:
        """启动时一次性预载全部音频；失败只记状态。"""
        self.audio.init(load_note_samples(NOTE_FILE))

    def _play(self, token: str) -> None:
        if not self.music_on or not self.audio.ready:
            return
        self.audio.play(token)

    def toggle_music(self, e: ft.Event) -> None:
        self.music_on = not self.music_on
        if not self.music_on:
            self.audio.stop()
        self._sync_music_ui()

    # ------------------------------------------------------------------ 输入
    def on_keyboard_event(self, e: ft.KeyboardEvent) -> None:
        """物理键盘：只在窗口聚焦时触发。"""
        if _DEBUG_KEYS:
            try:
                with open(_DEBUG_PATH, "a", encoding="utf-8") as f:
                    f.write(
                        f"key={e.key!r} shift={e.shift} ctrl={e.ctrl} "
                        f"alt={e.alt} meta={e.meta}\n"
                    )
            except Exception:
                pass
        if e.ctrl or e.alt or e.meta:
            return
        token = resolve_key_token(e.key, e.shift)
        if token is None:
            return
        self.on_key(token)

    def on_key(self, token: str) -> None:
        """唯一的输入入口：界面按钮与物理键盘走同一条路。"""
        if token == "C":
            self.expr = ""
            self.error_text = ""
            self.just_evaluated = False
        elif token == "⌫":
            if self.error_text:
                self.error_text = ""
                self.expr = ""
            else:
                self.expr = self.expr[:-1]
            self.just_evaluated = False
        elif token == "=":
            self._evaluate()
            self._play("=")
            self._sync_display()
            return
        else:
            if self.error_text:
                self.error_text = ""
                self.expr = ""
            if self.just_evaluated:
                self.just_evaluated = False
                if token.isdigit() or token == ".":
                    self.expr = ""
            if len(self.expr) >= calc.MAX_LEN:
                return
            if not calc.validate(self.expr + token):
                return
            self.expr += token
            self._play(token)

        self._sync_display()

    def _evaluate(self) -> None:
        if not self.expr:
            self.error_text = ""
            return
        try:
            self.expr = calc.evaluate(self.expr)
            self.error_text = ""
            self.just_evaluated = True
        except calc.CalcError:
            self.expr = ""
            self.error_text = "Error"
            self.just_evaluated = False

    # ------------------------------------------------------------------ 刷新
    def _sync_display(self) -> None:
        self.display_text.value = "Error" if self.error_text else (self.expr or "0")
        self.display_text.color = T.ERROR_FG if self.error_text else T.DISPLAY_FG
        try:
            self.display_text.update()
        except Exception:
            pass

    def _sync_music_ui(self) -> None:
        on = self.music_on and self.audio.ready
        if on:
            self.music_switch.bgcolor = T.SWITCH_ON_TRACK
            self.music_switch.border = None
            self.music_switch.alignment = ft.Alignment.CENTER_RIGHT
            self.music_thumb.bgcolor = T.SWITCH_ON_THUMB
            self.music_state.value = "音乐"
            self.music_state.color = T.MUTED
            self.music_switch.tooltip = f"已预载 {self.audio.sample_count} 个音，按键发声"
        else:
            self.music_switch.bgcolor = T.SWITCH_OFF_TRACK
            self.music_switch.border = ft.Border.all(1.5, T.SWITCH_OFF_BORDER)
            self.music_switch.alignment = ft.Alignment.CENTER_LEFT
            self.music_thumb.bgcolor = T.SWITCH_OFF_THUMB
            self.music_state.value = "仅计算"
            self.music_state.color = T.MUTED
            if not self.audio.ready:
                self.music_switch.tooltip = f"音频未就绪：{self.audio.error}"
            else:
                self.music_switch.tooltip = "音乐已关闭，只做计算"
        try:
            self.music_switch.update()
            self.music_state.update()
        except Exception:
            pass

    # ------------------------------------------------------------------ 退出
    def on_close(self, e: ft.Event) -> None:
        self.audio.close()


def main(page: ft.Page) -> None:
    ToneCalcApp(page)