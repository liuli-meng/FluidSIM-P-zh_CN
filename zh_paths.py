# -*- coding: utf-8 -*-
"""统一路径解析。

默认保持仓库原有的相对布局（仓库同级 ../Pneumatic软件/Pneumatic），
同时支持通过环境变量指定任意 FluidSIM-P 安装目录：
  FLUIDSIM_BASE_DIR    指向 Pneumatic 安装目录（含 bin/ 与 dida/）
  FLUIDSIM_BACKUP_DIR  原版文件备份目录（默认仓库下 backup/）
"""
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE_DIR = Path(os.environ.get("FLUIDSIM_BASE_DIR", str(HERE.parent / "Pneumatic软件" / "Pneumatic"))).resolve()
BACKUP_DIR = Path(os.environ.get("FLUIDSIM_BACKUP_DIR", str(HERE / "backup"))).resolve()
