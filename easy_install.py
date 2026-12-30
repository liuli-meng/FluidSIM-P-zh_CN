# -*- coding: utf-8 -*-
"""一键汉化安装器：自动备份原版文件、安装依赖并构建简体中文增强版。

用法：
  1. 双击 install_zh.bat，按提示输入或粘贴 FluidSIM-P 安装目录（含 bin/ 和 dida/ 的 Pneumatic 目录）。
  2. 命令行非交互运行：
     python easy_install.py --dir "D:\\...\\Pneumatic" --yes

安全说明：
  - 只会覆盖目标目录中的 8 个本地化产物文件；首次运行会把对应原版文件复制到 backup/，之后重复运行绝不覆盖已有原版备份。
  - 本脚本不分发任何 Festo 原版二进制，所有补丁都在你本机的原版文件上现场生成。
"""
import argparse
import hashlib
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# 已验证可逐字节重建的原版 fl_sim_p.exe SHA-256
KNOWN_ORIGINAL_EXE_SHA256 = "7a7212c6a4146d06a1764810be53ec97e1d01f644eb3bccd21382fc9ef44b887"

REQUIRED_INPUTS = [
    "bin/fl_sim_p.exe",
    "bin/ad_dsd.dll",
    "bin/AdMoSim.dll",
    "bin/fdezopc.dll",
    "bin/ad_anm.dll",
    "bin/ad_kb.dll",
    "dida/tv.ind",
]

BACKUP_ITEMS = [
    ("bin/fl_sim_p.exe", "bin/fl_sim_p.exe"),
    ("bin/ad_dsd.dll", "bin/ad_dsd.dll"),
    ("bin/AdMoSim.dll", "bin/AdMoSim.dll"),
    ("bin/fdezopc.dll", "bin/fdezopc.dll"),
    ("bin/ad_anm.dll", "bin/ad_anm.dll"),
    ("dida/tv.ind", "dida/tv.ind"),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_target(raw: str) -> Path | None:
    p = Path(raw.strip().strip('"').strip("'")).expanduser()
    if (p / "bin" / "fl_sim_p.exe").is_file():
        return p.resolve()
    sub = p / "Pneumatic"
    if (sub / "bin" / "fl_sim_p.exe").is_file():
        return sub.resolve()
    return None


def confirm(prompt: str, auto_yes: bool) -> bool:
    if auto_yes:
        return True
    ans = input(prompt + " [y/N]: ").strip().lower()
    return ans in ("y", "yes")


def ensure_deps() -> None:
    try:
        import pefile  # noqa: F401
        import capstone  # noqa: F401
        return
    except ImportError:
        pass
    print("[1/4] 缺少 pefile / capstone，正在安装 requirements.txt ...")
    req = str(HERE / "requirements.txt")
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-r", req])
    if r.returncode != 0:
        print("      默认源安装失败，尝试清华镜像 ...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", req, "-i", "https://pypi.tuna.tsinghua.edu.cn/simple"],
            check=True,
        )


def check_writable(target: Path) -> bool:
    probe = target / "bin" / ".zh_write_test"
    try:
        probe.write_bytes(b"ok")
        probe.unlink()
        return True
    except OSError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="FluidSIM-P 简体中文汉化一键安装")
    parser.add_argument("--dir", help="FluidSIM-P 的 Pneumatic 目录（或包含 Pneumatic 的目录）")
    parser.add_argument("--yes", action="store_true", help="跳过交互确认（仍需原版哈希校验通过，除非同时指定 --force）")
    parser.add_argument("--force", action="store_true", help="目标文件哈希与已知原版不一致时仍强制继续")
    args = parser.parse_args()

    default_candidate = (HERE.parent / "Pneumatic软件" / "Pneumatic").resolve()
    raw = args.dir
    if not raw and not args.yes:
        print("=" * 66)
        print("FluidSIM-P 简体中文汉化与增强 · 一键安装")
        print("请确保 FluidSIM 软件当前已完全退出，否则会占用文件导致写入失败。")
        print("=" * 66)
        tip = f"\n直接回车使用默认路径（{default_candidate}），或粘贴你的 Pneumatic 目录路径"
        raw = input(tip + ":\n> ").strip()
        if not raw:
            raw = str(default_candidate)
    elif not raw:
        raw = str(default_candidate)

    target = resolve_target(raw)
    if target is None:
        print(f"\n[错误] 在该目录下找不到 bin/fl_sim_p.exe：{raw}")
        print("请确认输入的是 FluidSIM-P 的 Pneumatic 目录（里面应包含 bin 和 dida 文件夹）。")
        return 2

    print(f"\n目标安装目录：{target}")
    missing = [rel for rel in REQUIRED_INPUTS if not (target / rel).is_file()]
    if missing:
        print("[错误] 目标目录缺少以下文件：" + ", ".join(missing))
        return 2

    if not check_writable(target):
        print("[错误] 目标目录没有写入权限（可能位于 C:\\Program Files 下且未提权）。")
        print("请右键以「管理员身份运行」终端后再执行，或将 FluidSIM 文件夹放到非系统盘目录后重试。")
        return 3

    exe_hash = sha256(target / "bin" / "fl_sim_p.exe")
    if exe_hash != KNOWN_ORIGINAL_EXE_SHA256:
        trusted_backup = HERE / "backup" / "bin" / "fl_sim_p.exe"
        if trusted_backup.is_file() and sha256(trusted_backup) == KNOWN_ORIGINAL_EXE_SHA256:
            print("\n检测到已保存的可信原版备份，目标目录此前已打补丁，将基于原版备份重新构建。")
        else:
            print("\n[提醒] 目标 fl_sim_p.exe 的 SHA-256 与已验证原版基线不一致：")
            print(f"  当前值：{exe_hash}")
            print("  基线值：" + KNOWN_ORIGINAL_EXE_SHA256)
            print("  可能原因：软件版本不同，或已被其他补丁修改过。")
            if args.force:
                print("  已通过 --force 指定，继续尝试构建。")
            elif args.yes:
                print("非交互模式下如需在未验证原版文件上强行构建，请显式追加 --force。本次已中止。")
                return 4
            elif not confirm("确认仍要继续尝试吗？", False):
                print("已取消。建议换一个干净的原版目录运行。")
                return 4

    # 备份原版文件：已存在的备份绝不覆盖，防止二次运行把汉化后的文件当成原版存进 backup
    print("\n[2/4] 检查并准备原版备份（backup/）...")
    backup_dir = HERE / "backup"
    copied = 0
    for rel_src, rel_dst in BACKUP_ITEMS:
        dst = backup_dir / rel_dst
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() and dst.stat().st_size > 0:
            continue
        shutil.copy2(target / rel_src, dst)
        copied += 1
    print(f"      新备份 {copied} 个文件（已存在的原版备份保持不变）。")

    # 清除只读属性：从 ISO / ZIP 拷贝出的原版文件常带只读位，会导致构建脚本覆盖失败
    for p in list(backup_dir.rglob("*")) + [target / r for r in REQUIRED_INPUTS] + [target / "bin/lang001.bin", target / "bin/lang_map.bin"]:
        if p.is_file():
            try:
                os.chmod(p, stat.S_IRWXU | stat.S_IROTH | stat.S_IWOTH)
            except OSError:
                pass

    ensure_deps()

    print("\n[3/4] 执行全量汉化与增强构建（build_all_zh.py）...")
    env = dict(os.environ, FLUIDSIM_BASE_DIR=str(target), FLUIDSIM_BACKUP_DIR=str(backup_dir))
    proc = subprocess.run([sys.executable, str(HERE / "build_all_zh.py")], cwd=str(HERE), env=env)
    if proc.returncode != 0:
        print("\n[失败] 构建未通过（若提示字节校验不一致，通常是输入文件不是受支持的原版版本）。")
        print(f"你的原版备份已保存在：{backup_dir}")
        return proc.returncode or 1

    print("\n[4/4] 完成！")
    print(f"已直接写入目标安装目录：{target}")
    print("现在启动 FluidSIM-P 即可看到简体中文界面、元件库搜索框与微软雅黑字体优化。")
    print(f"如需还原英文原版，可将 {backup_dir} 中备份的对应文件复制回目标目录。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
