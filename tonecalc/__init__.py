"""tonecalc —— 音乐计算器。

包结构：
    keymap      按键 → 音符 → 资源文件名（唯一的扩展入口）
    calculator  表达式白名单校验 + 自研求值器
    audio       pygame.mixer 封装，失败静默降级
    paths       开发期 / 打包后统一的资源读取
    theme       马卡龙配色与尺寸常量
    app         UI 组装与事件分发
"""

__version__ = "1.0.0"