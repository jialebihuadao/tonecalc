"""马卡龙配色与尺寸常量。改风格只改这里。"""

from __future__ import annotations

# ---------- 窗口与栅格 ----------
# v1.3：全出血布局（无外围留白），窗口高度按内容实测收紧
WIN_W = 380
WIN_H = 514
ROOT_PAD = 0           # 页面外边距（v1.3 起为 0，计算器本体铺满窗口）
CARD_PAD = 16          # 内容内边距
GAP = 9                # 按键间距

KEY_H = 56
KEY_RADIUS = 22
CARD_RADIUS = 28
DISPLAY_RADIUS = 20
DISPLAY_FONT = 34

# 4 等分栅格：左 3 列数字区 + 右 1 列运算符区（显式算宽度，避免 expand 比例误差）
INNER_W = WIN_W - 2 * ROOT_PAD - 2 * CARD_PAD
KEY_W = (INNER_W - 3 * GAP) / 4
LEFT_W = 3 * KEY_W + 2 * GAP
RIGHT_W = KEY_W
EQ_H = 5 * KEY_H + 4 * GAP - (3 * KEY_H + 3 * GAP)   # ＝ 竖跨两行的高度

# ---------- 颜色 ----------
PAGE_BG = "#FFFFFF"    # v1.3：窗口本体就是计算器，底色与内容一致
CARD_BG = "#FFFFFF"

DISPLAY_BG = "#F3F0FF"
DISPLAY_FG = "#4A4458"

KEY_BG = "#FFFFFF"
KEY_FG = "#5B5470"
KEY_BORDER = "#EFE9F7"

OP_BG = "#FFE3EC"
OP_FG = "#D14D72"

CLEAR_BG = "#FFE9D6"
CLEAR_FG = "#C97B3C"

BACK_BG = "#DFF3EC"
BACK_FG = "#3E8E7E"

EQ_BG = "#FFC8DD"
EQ_FG = "#8A3A57"

MUSIC_ON_BG = "#FFD6E7"
MUSIC_ON_FG = "#B0476E"
MUSIC_OFF_BG = "#EAE7F2"
MUSIC_OFF_FG = "#7A738C"

# 开关（药丸轨道 + 圆滑块，v1.5）
SWITCH_W = 46
SWITCH_H = 26
SWITCH_ON_TRACK = "#FFC8DD"     # 开：粉色轨道 + 白色滑块
SWITCH_ON_THUMB = "#FFFFFF"
SWITCH_OFF_TRACK = "#FFFFFF"    # 关：白底 + 淡紫描边 + 灰滑块（对齐图二的空心样式）
SWITCH_OFF_BORDER = "#DCD5E8"
SWITCH_OFF_THUMB = "#B3ACC4"

MUTED = "#9A93AD"
ERROR_FG = "#D9534F"

SHADOW = "#1F000000"
DOTS = ("#FFD6E7", "#FFE9D6", "#DFF3EC", "#E6E9FF")