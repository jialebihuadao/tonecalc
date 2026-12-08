"""tonecalc 入口。

开发期：  python main.py
自检：    python main.py --selftest   （或 音乐计算器.exe --selftest）
打包：    .\build.ps1

--selftest 不打开窗口，直接把「资源读取 / 音频预载 / 计算 / 键盘映射」的结果
写到当前目录的 selftest-report.txt，用来验证打包后的 exe 是否真的能跑。
"""

from __future__ import annotations

import sys
from pathlib import Path


def _selftest() -> int:
    # 延迟导入，自检不依赖 GUI
    from tonecalc.app import resolve_key_token
    from tonecalc.audio import AudioEngine
    from tonecalc.calculator import CalcError, evaluate
    from tonecalc.keymap import NOTE_FILE, NOTE_FREQ
    from tonecalc.paths import load_note_samples

    lines: list[str] = []
    failures = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal failures
        if not ok:
            failures += 1
        lines.append(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f"  -> {detail}" if detail else ""))

    lines.append(f"frozen={getattr(sys, 'frozen', False)}  exe={sys.executable}")
    lines.append(f"python={sys.version.split()[0]}")
    lines.append("")

    # 1) 资源读取
    samples = load_note_samples(NOTE_FILE)
    expected = len(NOTE_FILE)  # 按映射表动态计数，新增音符不用改这里
    check(f"音频文件数量 = {expected}", len(samples) == expected, f"{len(samples)}")
    empty = [k for k, v in samples.items() if not v]
    check(f"{expected} 个 wav 全部读到字节", not empty, f"空文件: {empty or '无'}")
    total = sum(len(v) for v in samples.values())
    lines.append(f"       音频总字节: {total}")

    # 2) 音频预载
    engine = AudioEngine()
    ready = engine.init(samples)
    check("pygame.mixer 初始化 + 预载成功", ready, engine.error or f"{engine.sample_count} 个 Sound")
    played = [k for k in NOTE_FILE if engine.play(k)]
    check(f"{expected} 个音都能播放", len(played) == expected, f"成功 {len(played)}/{expected}")
    engine.close()

    # 3) 计算
    cases = {"1+2": "3", "2*3+4": "10", "10/4": "2.5", "0.1+0.2": "0.3", "-5+3": "-2", "100/3": "33.33333333"}
    for expr, want in cases.items():
        try:
            got = evaluate(expr)
        except Exception as exc:  # noqa: BLE001
            got = f"异常 {exc}"
        check(f"计算 {expr} = {want}", got == want, got)

    for expr in ("1++", "1/0", "..", "1+", ".", "1a+2"):
        try:
            bad = evaluate(expr)
        except CalcError:
            continue
        except Exception as exc:  # noqa: BLE001
            check(f"非法 {expr} 应抛 CalcError", False, f"抛了 {type(exc).__name__}")
            continue
        check(f"非法 {expr} 应报错", False, f"却返回 {bad}")

    # 4) 键盘映射
    key_cases = [
        ("1", False, "1"), ("=", False, "="), ("=", True, "+"), ("8", True, "*"),
        ("/", False, "/"), ("5", True, None), ("", True, None), ("A", False, None),
        ("Enter", False, "="), ("Backspace", False, "⌫"), ("Escape", False, "C"),
    ]
    for key, shift, want in key_cases:
        got = resolve_key_token(key, shift)
        check(f"键 {key!r} shift={shift} -> {want!r}", got == want, repr(got))

    # 5) 音符表一致性
    check("NOTE_FREQ 与 NOTE_FILE 键一致", set(NOTE_FREQ) == set(NOTE_FILE))

    lines.append("")
    lines.append(f"结果：{'全部通过' if failures == 0 else str(failures) + ' 项失败'}")
    report = "\n".join(lines)

    out = Path.cwd() / "selftest-report.txt"
    try:
        out.write_text(report, encoding="utf-8")
    except OSError:
        pass
    # 控制台可能是 GBK（中文 Windows 默认），遇到 ⌫ 这类字符会抛 UnicodeEncodeError，
    # 那只影响终端回显，不影响报告文件；这里降级成 replace 保证不中断。
    try:
        print(report)
    except UnicodeEncodeError:
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(report)
        except Exception:
            pass
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        raise SystemExit(_selftest())

    import flet as ft

    from tonecalc.app import main

    # view=FLET_APP：桌面原生窗口，不起浏览器
    ft.run(main, view=ft.AppView.FLET_APP, assets_dir=None)