import re

import requests
import subprocess
import sys
import cv2
import numpy as np
from PIL import ImageGrab
import os
import time
def kill(proc_name: str):
    cmd = ["taskkill", "/f", "/im", proc_name]
    ret = subprocess.run(cmd, capture_output=True, text=True)
    print(ret.stdout)
    if ret.stderr:
        print(ret.stderr)


def intstring(file_path: str, line_num: int):
    """
    读取指定行，移除首尾换行符\r\n，行内内容原样保留
    :param line_num: 行号，从1开始计数
    """
    with open(file_path, "r", encoding="utf-8") as f:
        for index, line in enumerate(f, start=1):
            if index == line_num:
                # 只删除首尾 \r 和 \n，行内任何字符不动
                return line.rstrip("\r\n")
    return None
def file_numb(file):
    with open(file, "r", encoding="utf-8") as f:
        line_num = 0
        for line in f:
            line_num += 1
        return line_num

def MAP(file_path: str, encoding="utf-8") -> dict:
    data = {}
    with open(file_path, "r", encoding=encoding) as f:
        for line in f:
            line = line.strip()
            # 跳过空行、注释行（#开头）
            if not line or line.startswith("#"):
                continue
            # 按第一个=分割，value里面允许出现=
            if "=" in line:
                k, v = line.split("=", 1)
                data[k.strip()] = v.strip()
    return data

def capture_screen() -> np.ndarray:
    """全屏截屏，返回BGR图像"""
    pil_img = ImageGrab.grab()
    rgb_arr = np.array(pil_img)
    bgr_img = cv2.cvtColor(rgb_arr, cv2.COLOR_RGB2BGR)
    return bgr_img


def capture_screen() -> np.ndarray:
    """全屏截屏，返回BGR图像"""
    pil_img = ImageGrab.grab()
    rgb_arr = np.array(pil_img)
    bgr_img = cv2.cvtColor(rgb_arr, cv2.COLOR_RGB2BGR)
    return bgr_img

def calc_pixel_diff(cropped_img: np.ndarray, template_img: np.ndarray) -> tuple[float, int]:
    """
    【像素级对比】
    返回：不同像素占比, 差异像素总数
    两个图片必须同样大小
    """
    # 转灰度对比，如果你想RGB三通道完全一致，删掉这两行
    gray_crop = cv2.cvtColor(cropped_img, cv2.COLOR_BGR2GRAY)
    gray_temp = cv2.cvtColor(template_img, cv2.COLOR_BGR2GRAY)

    # 计算像素差值绝对值
    diff = cv2.absdiff(gray_crop, gray_temp)
    # 阈值：差值>15判定为不同像素（0~255，可以调，越小越严格）
    _, diff_mask = cv2.threshold(diff, 15, 255, cv2.THRESH_BINARY)
    diff_pixels = np.count_nonzero(diff_mask)
    total_pixels = diff_mask.shape[0] * diff_mask.shape[1]
    diff_ratio = diff_pixels / total_pixels
    return diff_ratio, diff_pixels


def ShiBie(template_path: str, x1:int, y1:int, x2:int, y2:int, interval: float):
    """
    循环等待画面像素匹配
    :param template_path: 模板图片路径
    :param x1: 左上角X
    :param y1: 左上角Y
    :param x2: 右下角X
    :param y2: 右下角Y
    :param interval: 每次检测间隔(秒)
    """
    # 模板不存在，保存当前截图为模板
    if not os.path.exists(template_path):
        screen = capture_screen()
        crop_region = screen[y1:y2, x1:x2]
        cv2.imwrite(template_path, crop_region)
        print(f"模板不存在，已保存当前区域为模板：{template_path}")
        return True

    template = cv2.imread(template_path)
    if template is None:
        raise FileNotFoundError("模板图片读取失败")
    t_h, t_w = template.shape[:2]

    print(f"开始像素级循环检测，区域({x1},{y1}) -> ({x2},{y2})，间隔{interval}s")
    print(f"判定规则：差异像素占比 <= 0.02 则判定匹配（最多允许2%像素不同）")

    while True:
        screen = capture_screen()
        s_h, s_w = screen.shape[:2]
        if x1 <0 or y1<0 or x2>s_w or y2>s_h or x2<=x1 or y2<=y1:
            raise ValueError("裁剪坐标非法")

        crop_region = screen[y1:y2, x1:x2]
        crop_h, crop_w = crop_region.shape[:2]
        if crop_w != t_w or crop_h != t_h:
            raise ValueError(f"裁剪区域尺寸({crop_w},{crop_h})与模板({t_w},{t_h})不一致！")

        diff_ratio, diff_count = calc_pixel_diff(crop_region, template)
        same_ratio = 1.0 - diff_ratio
        print(f"相同像素比例：{same_ratio:.4f} | 差异像素:{diff_count}")

        # 阈值：差异像素 <=2% 判定成功，你可以修改这个数值
        if diff_ratio <= 0.3:
            print("✅ 像素匹配达标，退出循环")
            return True
        time.sleep(interval)


def TShiBie(template_path: str, x1:int, y1:int, x2:int, y2:int, interval: float):
    """
    循环等待画面像素匹配
    :param template_path: 模板图片路径
    :param x1: 左上角X
    :param y1: 左上角Y
    :param x2: 右下角X
    :param y2: 右下角Y
    :param interval: 每次检测间隔(秒)
    """
    # 模板不存在，保存当前截图为模板
    if not os.path.exists(template_path):
        screen = capture_screen()
        crop_region = screen[y1:y2, x1:x2]
        cv2.imwrite(template_path, crop_region)
        print(f"模板不存在，已保存当前区域为模板：{template_path}")
        return True

    template = cv2.imread(template_path)
    if template is None:
        raise FileNotFoundError("模板图片读取失败")
    t_h, t_w = template.shape[:2]

    print(f"开始像素级循环检测，区域({x1},{y1}) -> ({x2},{y2})，间隔{interval}s")
    print(f"判定规则：差异像素占比 <= 0.02 则判定匹配（最多允许2%像素不同）")
    screen = capture_screen()
    s_h, s_w = screen.shape[:2]
    if x1 <0 or y1<0 or x2>s_w or y2>s_h or x2<=x1 or y2<=y1:
        raise ValueError("裁剪坐标非法")

    crop_region = screen[y1:y2, x1:x2]
    crop_h, crop_w = crop_region.shape[:2]
    if crop_w != t_w or crop_h != t_h:
        raise ValueError(f"裁剪区域尺寸({crop_w},{crop_h})与模板({t_w},{t_h})不一致！")

    diff_ratio, diff_count = calc_pixel_diff(crop_region, template)
    same_ratio = 1.0 - diff_ratio
    print(round(same_ratio, 4))
    return round(same_ratio, 4)


def name_config(name):
    url='http://pandian.jzj.cn/pandian/MDH00103/OP100015/index?userid='+name
    req=requests.get(url)
    mz=re.findall('】(.*?)" readonly = "true"/>',req.text,re.S)
    db=re.findall('<input type="hidden" name="placepointid" value="(.*?)"',req.text,re.S)
    bgz=re.findall('<input type="hidden" name="storageid" value="(.*?)"',req.text,re.S)
    zmdb=re.findall('<input type="text" style="width:12rem; display: inline-block;margin-top:0" value="【(.*?)】',req.text,re.S)
    config={}
    config['zmdb']=zmdb[0]
    config['mz']=mz[0]
    config['db']=db[0]
    config['bgz']=bgz[0]
    return config

from datetime import date, timedelta

def s_date(offset_days:int=0):
    target_day = date.today() + timedelta(days=offset_days)
    return target_day.strftime("%Y%m%d")
