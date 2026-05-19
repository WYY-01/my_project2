@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

echo.
echo ============================================================
echo   文档内容提取器 - 一键打包脚本
echo ============================================================
echo.

REM ---------- 检查 venv ----------
if not exist ".venv\Scripts\python.exe" (
    echo [X] 未找到 backend\.venv 虚拟环境
    echo     请先按 README 步骤建立 venv 并安装 requirements.txt
    exit /b 1
)

REM ---------- 1. 前端 build ----------
echo [1/3] 构建前端 dist...
pushd ..\frontend
if not exist "node_modules" (
    echo     首次构建,先 npm install...
    call npm install
    if errorlevel 1 (
        echo [X] npm install 失败
        popd
        exit /b 1
    )
)
call npm run build
if errorlevel 1 (
    echo [X] 前端构建失败
    popd
    exit /b 1
)
popd
echo     OK -^> frontend\dist

REM ---------- 2. 装 PyInstaller ----------
echo.
echo [2/3] 检查 PyInstaller...
.venv\Scripts\python.exe -m pip show pyinstaller > nul 2>&1
if errorlevel 1 (
    echo     未安装,正在安装...
    .venv\Scripts\python.exe -m pip install pyinstaller
    if errorlevel 1 (
        echo [X] PyInstaller 安装失败
        exit /b 1
    )
)
echo     OK

REM ---------- 3. PyInstaller 打包 ----------
echo.
echo [3/3] PyInstaller 打包中... (首次约 3-10 分钟,会拉 torch/chromadb 等大库)
REM --distpath ../  让产物落到项目根目录,而不是 backend/dist
.venv\Scripts\python.exe -m PyInstaller build_exe.spec --noconfirm --clean --distpath "../" --workpath "./build"
if errorlevel 1 (
    echo [X] 打包失败
    exit /b 1
)

echo.
echo ============================================================
echo   完成!
echo ============================================================
echo   产物: ..\DocExtractor\DocExtractor.exe  (项目根目录下)
echo.
echo   使用方法:
echo     1. 把整个 dist\DocExtractor\ 目录复制到任意位置 (整体不可拆分)
echo     2. 在该目录内创建 .env 文件,填入 DEEPSEEK_API_KEY
echo        (可直接复制 backend\.env 过去)
echo     3. 双击 DocExtractor.exe,会自动启动后端 + 打开浏览器
echo.
endlocal
