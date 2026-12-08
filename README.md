# tonecalc · 音乐计算器

一个常驻桌面的小计算器，按数字键会**弹出对应的音**。C4–C6 连续音阶，15 个按键各有一个音，像弹卡林巴一样算数。

![界面预览](./预览-tonecalc.png)

## 特性

- **算数 + 弹琴一体**：`0-9` 对应 C4–E5，`+ - × ÷` 接 F5–B5，`=` 收在高八度主音 C6
- **一键静音**：左上角药丸开关，开 = 计算并发声，关 = 纯计算器
- **键盘全支持**：主键盘、数字小键盘、`Enter` 等于 `=`，`Backspace` 退格，`Esc` 清空
- **不用 `eval`**：自研递归下降求值器，只放行 `0-9 . + - * /`，非法表达式显示 `Error` 不崩溃
- **音频失败不影响计算**：pygame 出任何问题只降级为「音乐不可用」，计算器照常工作
- **单文件 exe**：`dist\tonecalc.exe` 约 70 MB，双击即用，无控制台窗口、无浏览器

## 快速开始

需要 Python 3.10+。

```bash
pip install -r requirements.txt
python main.py
```

首次运行 Flet 会自动下载桌面客户端（约 43 MB，一次性缓存到 `%USERPROFILE%\.flet`）。

## 按键映射

| 按键 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 0 | + | - | × | ÷ | = |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 音名 | C4 | D4 | E4 | F4 | G4 | A4 | B4 | C5 | D5 | E5 | F5 | G5 | A5 | B5 | C6 |
| 频率 | 261.6 | 293.7 | 329.6 | 349.2 | 392.0 | 440.0 | 493.9 | 523.3 | 587.3 | 659.3 | 698.5 | 784.0 | 880.0 | 987.8 | 1046.5 |

`.` `C` `←` 是编辑键，不出声。音色为基频 + 2/3/4 次泛音叠加 + 指数衰减包络（马林巴质感），44100 Hz / 16 bit / 单声道。

## 打包

```powershell
.\build.ps1
```

产物：`dist\tonecalc.exe`（flet pack / PyInstaller onefile）。

注意 `build.ps1` 里固定带了 `--add-data "tonecalc/res;tonecalc/res"`，手工打包时漏掉会出现「能起、能算、但音乐不可用」——包里没有 wav。

自查方式：

```powershell
.\dist\tonecalc.exe --selftest
```

不弹窗，把资源读取、音频预载、计算、键盘映射的检查结果写到当前目录 `selftest-report.txt`。

## 项目结构

```
tonecalc/
├─ main.py              入口，含 --selftest
├─ build.ps1            一键打包
├─ assets/              应用图标
├─ tonecalc/
│  ├─ app.py            UI 组装 + 事件绑定 + 状态机
│  ├─ calculator.py     白名单校验 + 自研求值器
│  ├─ audio.py          pygame.mixer 封装，失败静默降级
│  ├─ keymap.py         按键 → 音高 → wav 文件名的映射表
│  ├─ paths.py          资源读取（磁盘文件 / 包内 zip 双通道）
│  ├─ theme.py          马卡龙配色与尺寸
│  └─ res/wav/          15 个 wav 音频（内嵌资源）
└─ tools/gen_wav.py     一次性生成 wav 的脚本（不参与运行）
```

资源读取走双通道：优先按真实文件读，读不到则用 `importlib.resources`，因此开发期、PyInstaller onefile、Flutter 打包三种形态共用一套代码，不用改路径。

## 扩展

`tonecalc/keymap.py` 是唯一入口，加一个音只需两步：

1. 在 `NOTE_FREQ` / `NOTE_FILE` 各加一条；
2. 在 `tonecalc/res/wav/` 放同名 wav。

界面网格与键盘分发会自动跟随。

## 文档

设计与取舍的完整记录见 [开发文档.md](./开发文档.md)——包含环境体检结论、为什么放弃 `flet build`（Flutter 链必须是文件夹产物，做不到单 exe）、Flet 键盘事件 `Shift` 语义的踩坑、以及逐版本的变更记录。

## 已知限制

- 只在窗口获得焦点时响应按键，切走即不响应（设计目标）
- onefile 冷启动需解压到临时目录，约 1–3 秒
- 若数字小键盘完全没反应，先检查 Windows「设置 → 辅助功能 → 鼠标 → 使用鼠标键」是否开启——它会征用整个小键盘，任何程序都收不到