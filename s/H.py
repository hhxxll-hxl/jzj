# -*- coding: utf-8 -*-
"""
时间库 timekit
============================================================
now()        返回 datetime 对象，支持增减时间
now_str()    返回 "xxxx年yy月dd日" 字符串（默认格式）
format_dt()  把任意 datetime 格式化成 "xxxx年yy月dd日"

参数说明（全部可选，正数往后、负数往前，可任意组合）：
    years / months / weeks / days / hours / minutes / seconds

自动判断年月日：
    · 跨年自动进位/退位：2026-12-31 + 1天 -> 2027-01-01
    · 月末自动收敛：1月31日 +1个月 -> 2月28日（闰年 29 日）
    · 月份按自然月计算，不使用"30天=1月"的近似算法

用法示例（在同一目录下）：
    from 测试 import now_str, now

    now_str()                      # '2026年12月31日'
    now_str(days=1)                # '2027年01月01日'
    now_str(months=-1)             # '2026年11月30日'
    now_str(years=-1, days=1)      # '2025年01月01日'
    now_str(fmt="%Y%m%d")          # '20261231'
    now(hours=-3)                  # datetime.datetime(2026, 12, 31, ...)
"""

from datetime import datetime, timedelta
import calendar

__all__ = ["now", "now_str", "format_dt", "shift"]

# 默认输出格式：xxxx年yy月dd日
DEFAULT_FORMAT = "%Y年%m月%d日"


def _shift_months(dt: datetime, months: int) -> datetime:
    """按自然月平移，自动处理跨年和月末天数不足的情况。"""
    total = dt.year * 12 + (dt.month - 1) + months
    year, month0 = divmod(total, 12)
    month = month0 + 1
    # 目标月最大天数，超出则收敛到当月最后一天
    day = min(dt.day, calendar.monthrange(year, month)[1])
    return dt.replace(year=year, month=month, day=day)


def shift(base: datetime = None, *, years=0, months=0, weeks=0,
          days=0, hours=0, minutes=0, seconds=0) -> datetime:
    """在指定时间上做增减；base 为空时用当前时间。"""
    base = base or datetime.now()

    # 年月优先按自然月平移，再由 timedelta 处理其余单位
    if years or months:
        base = _shift_months(base, years * 12 + months)

    delta = timedelta(weeks=weeks, days=days, hours=hours,
                      minutes=minutes, seconds=seconds)
    return base + delta if delta else base


def now(years=0, months=0, weeks=0, days=0, hours=0,
        minutes=0, seconds=0) -> datetime:
    """当前时间（可增减），返回 datetime 对象。"""
    return shift(datetime.now(), years=years, months=months, weeks=weeks,
                 days=days, hours=hours, minutes=minutes, seconds=seconds)


def format_dt(dt: datetime, fmt: str = DEFAULT_FORMAT) -> str:
    """把 datetime 转成字符串，默认 "xxxx年yy月dd日"。"""
    return dt.strftime(fmt)


def now_str(years=0, months=0, weeks=0, days=0, hours=0,
            minutes=0, seconds=0, fmt: str = DEFAULT_FORMAT) -> str:
    """当前时间（可增减）直接返回字符串，默认 "xxxx年yy月dd日"。"""
    return format_dt(
        now(years=years, months=months, weeks=weeks, days=days,
            hours=hours, minutes=minutes, seconds=seconds),
        fmt,
    )


if __name__ == "__main__":
    print("当前时间      :", now_str())
    print("明天          :", now_str(days=1))
    print("昨天          :", now_str(days=1 - 2))
    print("下个月        :", now_str(months=1))
    print("上个月        :", now_str(months=-1))
    print("明年今天      :", now_str(years=1))
    print("去年今天      :", now_str(years=-1))
    print("加 2 小时     :", now_str(hours=2))
    print("减 90 分钟    :", now_str(minutes=-90))
    print("纯数字格式    :", now_str(fmt="%Y%m%d",days=-7))
    print("datetime 对象 :", now(hours=-3))
