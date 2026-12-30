@echo off
chcp 936 >nul
title npserver 补丁 - 拒绝更新并改 MAC
cd /d "%~dp0"

rem ===== 程序目录，如果搬了位置只改这一行 =====
set "NP=C:\Users\huang\download\npserver"

echo ============================================================
echo    拒绝更新 + 修改上报的网卡地址
echo ============================================================
echo.

if not exist "%NP%\lib" (
    echo [!!] 找不到程序目录: %NP%
    echo      请用记事本打开本文件，修改 set "NP=..." 那一行
    echo.
    pause
    exit /b 1
)

echo [1/5] 检查程序是否运行 ...
tasklist /fi "imagename eq npserver.exe" 2>nul | find /i "npserver.exe" >nul
if not errorlevel 1 (
    echo [!!] npserver 正在运行，请先完全退出（任务栏图标右键退出）
    echo.
    pause
    exit /b 1
)
echo       未运行，可以修改文件。
echo.

echo [2/5] 检查 Java 环境 ...
set "JAVA=%NP%\jre\bin\java.exe"
if not exist "%JAVA%" (
    echo [!!] 找不到 %NP%\jre\bin\java.exe
    pause
    exit /b 1
)
echo       使用程序自带 Java。
echo.

echo [3/5] 检查补丁工具 ...
set "TOOL=%~dp0_补丁工具"
if not exist "%TOOL%\asm-9.7.jar" (
    echo [!!] 缺少 _补丁工具\asm-9.7.jar
    pause
    exit /b 1
)
echo       工具齐全。
echo.

echo [4/5] 备份原始文件 ...
set "BAK=%~dp0_原始备份"
if not exist "%BAK%" mkdir "%BAK%"
for %%f in ("%NP%\lib\npserver_c-*.jar") do (
    if not exist "%BAK%\%%~nxf.orig" (
        copy /y "%%f" "%BAK%\%%~nxf.orig" >nul
        echo       已备份 %%~nxf
    ) else (
        echo       已有备份 %%~nxf.orig，不覆盖
    )
)
echo.

echo [5/5] 打入补丁 ...
for %%f in ("%NP%\lib\npserver_c-*.jar") do (
    echo.
    echo ---- %%~nxf ----
    echo   [a] 固定上报的网卡地址 ...
    "%JAVA%" -cp "%TOOL%\asm-9.7.jar;%TOOL%" PatchMac "%%f" "com/inca/npclient/system/LoginDialogForSplash"
    if errorlevel 1 goto fail
    echo   [b] 关闭自动更新覆盖 ...
    "%JAVA%" -cp "%TOOL%\asm-9.7.jar;%TOOL%" PatchSkipUpdate "%%f" "com/inca/npclient/download/LauncherManager" "loadLuncherjars"
    if errorlevel 1 goto fail
)

echo.
echo ============================================================
echo    完成
echo.
echo    登录框"网卡"应显示: 04-D9-C8-C3-A0-3C
echo    客户端不会再自动更新
echo ============================================================
pause
exit /b 0

:fail
echo.
echo [XX] 失败，请把上面的信息发给技术人员。
pause
exit /b 1
