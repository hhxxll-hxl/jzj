@echo off
chcp 936 >nul
title npserver 补丁 - 状态检查
cd /d "%~dp0"

rem ===== 程序目录，如果搬了位置只改这一行 =====
set "NP=C:\Users\huang\download\npserver"

echo ============================================================
echo    当前状态
echo ============================================================
echo.

if not exist "%NP%\lib" (
    echo [!!] 找不到程序目录: %NP%
    pause
    exit /b 1
)

echo 程序目录: %NP%
echo.

echo [运行状态]
tasklist /fi "imagename eq npserver.exe" 2>nul | find /i "npserver.exe" >nul
if errorlevel 1 (
    echo    未运行
) else (
    echo    正在运行
)
echo.

echo [jar 状态]
for %%f in ("%NP%\lib\npserver_c-*.jar") do (
    echo    文件: %%~nxf    %%~zf 字节
    if %%~zf GTR 2008000 (
        echo    判断: 已打补丁（网卡被固定，自动更新已关闭）
    ) else (
        echo    判断: 原版（自动更新正常，网卡为真实地址）
    )
)
echo.

echo [备份情况]
set "CNT=0"
for %%b in ("%~dp0_原始备份\*.jar.orig") do (
    echo    %%~nxb   %%~zb 字节
    set "CNT=1"
)
if "%CNT%"=="0" echo    无备份

echo.
echo ============================================================
pause
exit /b 0
