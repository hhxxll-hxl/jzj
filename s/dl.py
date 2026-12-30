import os, subprocess
from time import sleep
import pyperclip
from pyautogui import click, doubleClick, hotkey, press, write
from s import *
def dl(gh,mm):
    dir_path = os.path.dirname(os.path.abspath(__file__))  # 当前目录
    # 当前脚本所在目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # 2访问上一级目录
    parent_dir = os.path.join(current_dir, "../..")
    # 转为绝对路径（消除 .. 符号）
    parent_dir = os.path.abspath(parent_dir)
    # 3.上一级目录
    grand_dir = os.path.abspath(os.path.join(current_dir, "../"))
    print(dir_path)
    res=dir_path+"\\res\\"
    kill("npserver.exe")
        # ========== 改成你自己的路径 ==========
    exe_path = r"C:\Users\huang\download\npserver\npserver.exe"  # 程序完整路径
        # ====================================

        # 自动获取程序所在文件夹（关键！）
    work_dir = os.path.dirname(exe_path)

        # 【核心】完全模拟 CMD 手动启动，100% 不闪退
    subprocess.Popen(
            [exe_path],
            cwd=work_dir,  # 强制在程序目录运行（和CMD一致）
            shell=True,  # 用系统shell启动
            creationflags=subprocess.CREATE_NEW_CONSOLE  # 新开独立窗口
        )
    ShiBie(res + '\\img1.png', 876, 503, 964, 539, 1)
    sleep(2)
    doubleClick(1043, 527)
    sleep(2)
    write(gh)
    sleep(2)
    press('enter')
    sleep(2)
    write(mm)
    sleep(2)
    press('enter')
    sleep(2)
    click(1044, 600)
    while  True:
        t1 = TShiBie(res + "//dz5.png", 979, 724, 1126, 744, 1)
        if t1 >= 0.7:
            sleep(1)
            click(1080, 728)
            sleep(1)
            break

        t2 = TShiBie(res + "//dz4.png", 980, 702, 1117, 721, 1)
        if t2 >= 0.7:
            sleep(1)
            click(1082, 708)
            sleep(1)
            break

        t3 = TShiBie(res + "//dz6.png", 977, 745, 1117, 766, 1)
        if t3 >= 0.7:
            sleep(1)
            click(1054, 751)
            sleep(1)
            break

        t4 = TShiBie(res + "//dz3.png", 981, 677, 1120, 700, 1)
        if t4 >= 0.7:
            sleep(1)
            click(1054, 693)
            sleep(1)
            break

        t7 = TShiBie(res + "//dz7.png", 981, 739, 1110, 762, 1)
        if t7 >= 0.7:
            sleep(1)
            click(1102, 758)
            sleep(1)
            break

        t8 = TShiBie(res + "//dz8.png", 978, 722, 1120, 740, 1)
        if t8 >= 0.7:
            sleep(1)
            click(1069, 728)
            sleep(1)
            break

    # 循环5次按回车（上面所有识别都没命中才会执行到这里）
    for _ in range(5):
        press('enter')
        sleep(0.3)
