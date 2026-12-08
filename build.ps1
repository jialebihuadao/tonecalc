# 打包为单个 exe（路线 A：flet pack = PyInstaller）
#
# 用法（在 D:\tonecalc 下）：
#   .\build.ps1
# 产物：
#   dist\tonecalc.exe      ← 单文件，双击即用，带自定义图标
#
# 说明：
# - 不需要 Visual Studio；PyInstaller 首次会被自动安装。
# - ⚠ --add-data "tonecalc/res;tonecalc/res" 不能漏：漏了就会出现
#   「音乐 不可用 / 计算正常」——程序不崩，但包里没有 wav。
# - 图标来自 assets\icon.ico（多尺寸 16~256，四角透明）。
# - 首次冷启动需解压到临时目录，约 1~3 秒，属 onefile 正常现象。

param(
    [switch]$SkipDeps
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$py = Join-Path $root ".venv\Scripts\python.exe"
$flet = Join-Path $root ".venv\Scripts\flet.exe"

if (-not (Test-Path $py)) { throw "找不到虚拟环境：$py（先执行 python -m venv .venv）" }

if (-not $SkipDeps) {
    Write-Host "==> 安装 PyInstaller"
    & $py -m pip install --upgrade pyinstaller -q
}

Write-Host "==> flet pack"
& $flet pack main.py `
    -n "tonecalc" `
    -i "assets\icon.ico" `
    --add-data "tonecalc/res;tonecalc/res" `
    --product-name "tonecalc" `
    --file-description "tonecalc" `
    --product-version "1.0.0" `
    --file-version "1.0.0.0" `
    -y

if ($LASTEXITCODE -ne 0) { throw "打包失败，退出码 $LASTEXITCODE" }

$exe = Join-Path $root "dist\tonecalc.exe"
if (Test-Path $exe) {
    $mb = [math]::Round((Get-Item $exe).Length / 1MB, 1)
    Write-Host "==> 完成：$exe（$mb MB）"
} else {
    Write-Host "==> 未找到预期产物，请检查 dist 目录"
}