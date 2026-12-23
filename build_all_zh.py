# -*- coding: utf-8 -*-
r"""Rebuild every localized resource from the original backup.

Run this from 汉化工具:
    python build_all_zh.py

The scripts resolve all paths relative to this directory and
..\Pneumatic软件\Pneumatic, so the checkout can be moved as a whole.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = [
    "build_lang001.py",
    "build_lang_map.py",
    "patch_pe_resources.py",
    "patch_anm_and_dida.py",
    # Must be last: restores .rsrc VirtualSize / resource directory size from the
    # original backup, otherwise LoadLibrary fails with 0xC000007B on the DLLs.
    "fix_rsrc_vsize.py",
    # Component-library typography: Microsoft YaHei with tuned caption weight
    # and heading height; other Arial-based UI fonts remain untouched.
    "patch_font_yahei.py",
    # Add the search bar / label hint section on top of the verified font
    # build. Its pre-search baseline is checked by SHA-256 before patching.
    "build_tooltip_search.py",
    # The shipped binaries include tuned dialog geometry and typography that
    # must survive a clean rebuild. Fail loudly if any output drifts.
    "verify_expected_outputs.py",
]


def main():
    for step in STEPS:
        path = HERE / step
        print(f"===== {step} =====", flush=True)
        subprocess.run([sys.executable, str(path)], cwd=str(HERE), check=True)
    print("===== 汉化重建完成，全部产物与测试基线逐字节一致 =====")


if __name__ == "__main__":
    main()
