@echo off
chcp 936 >nul
title npserver 补丁 - 恢复更新并还原原版
cd /d "%~dp0"

rem ===== 程序目录，如果搬了位置只改这一行 =====
set "NP=C:\Users\huang\download\npserver"

echo ============================================================
echo    恢复原版：撤销补丁、恢复自动更新
echo ============================================================
echo.

if not exist "%NP%\lib" (
    echo [!!] 找不到程序目录: %NP%
    echo      请用记事本打开本文件，修改 set "NP=..." 那一行
    echo.
    pause
    exit /b 1
)

echo [1/4] 检查程序是否运行 ...
tasklist /fi "imagename eq npserver.exe" 2>nul | find /i "npserver.exe" >nul
if not errorlevel 1 (
    echo [!!] npserver 正在运行，请先完全退出（任务栏图标右键退出）
    echo.
    pause
    exit /b 1
)
echo       未运行，可以还原。
echo.

echo [2/4] 检查备份 ...
if not exist "%~dp0_原始备份\*.jar.orig" (
    echo [!!] _原始备份 里没有 .orig 文件，无法还原
    pause
    exit /b 1
)
echo       备份存在。
echo.

echo [3/4] 还原 jar ...
for %%f in ("%~dp0_原始备份\*.jar.orig") do (
    if exist "%NP%\lib\%%~nf" (
        copy /y "%%f" "%NP%\lib\%%~nf" >nul
        echo       已还原 %%~nf
    ) else (
        echo       跳过 %%~nf（程序目录里没有同名文件）
    )
)
echo.

echo [4/4] 核对结果 ...
for %%f in ("%NP%\lib\npserver_c-*.jar") do (
    echo       %%~nxf  %%~zf 字节
)

echo.
echo ============================================================
echo    已恢复原版
echo.
echo    客户端恢复正常的更新流程，
echo    登录框"网卡"会变回本机真实地址。
echo ============================================================
pause
exit /b 0
