"""入口壳：双击或 python 运行本文件，等同于运行同目录的 wx_decrypt.py。

真正的代码在 wx_decrypt.py（英文名，方便批处理调用不受编码影响）。
"""

import runpy
import sys
from pathlib import Path

TARGET = Path(__file__).with_name("wx_decrypt.py")
if not TARGET.is_file():
    sys.exit(f"找不到 {TARGET}，请把它放在同一目录。")

sys.argv[0] = str(TARGET)
runpy.run_path(str(TARGET), run_name="__main__")
