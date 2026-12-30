# FluidSIM-P 简体中文汉化与增强工具

![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-blue) ![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![License](https://img.shields.io/badge/License-MIT-green)

面向 Festo **FluidSIM-P** 的可复现简体中文汉化与增强工具链：界面与元件库全量汉化、对话框布局防截断、**微软雅黑字体清晰度优化**、**元件库实时搜索栏**增强。

> [!IMPORTANT]
> **版权声明**：本仓库仅提供汉化构建脚本、词条映射、二进制补丁逻辑与技术文档，**不包含任何受版权保护的 Festo FluidSIM 原版程序文件（`.exe` / `.dll` / 原版资源）**。请使用你自己的正版/已安装原版软件，补丁在你本机的文件上现场生成。

## 效果预览

**元件库字体与实时搜索栏前后对比：**

![字体与搜索栏优化前后对比](docs/images/opt_before_after.png)

**完整汉化后的运行效果（含元件库搜索框）：**

![完整汉化后的界面效果](docs/images/opt_final_installed.png)

## 主要特性

- **全量简体中文本地化**：界面菜单、对话框、状态栏、提示语、元件库分类与元件名汉化；固化 21 个对话框模板的控件几何布局调整，避免中文变长后被截断；修复 GBK 长标签劈断双字节字符问题。
- **微软雅黑字体优化**：仅针对元件库字体回退分支切换为微软雅黑并微调字重/行高，解决低分辨率下中文笔画发虚问题，不影响其它默认界面字体。
- **元件库实时搜索栏**：为元件库面板注入「搜索:」输入框与「清空」按钮（支持 `Ctrl+F` 聚焦、50 ms 防抖、回车立即过滤、中英文名称同时匹配）。
- **逐字节构建校验**：构建结束自动对照 `expected_outputs.json` 校验 8 个关键产物的字节数与 SHA-256，任何字节漂移都会报错而不是静默放行。

## 一键安装（推荐）

环境要求：**Windows 10 / 11**（已安装微软雅黑字体）+ **Python 3.10+**（安装 Python 时勾选 `Add python.exe to PATH`）。

1. 下载 [Releases](https://github.com/liuli-meng/FluidSIM-P-zh_CN/releases) 中的 `FluidSIM-P-zh_CN-toolkit.zip` 解压（或直接 `git clone` 本仓库）。解压后**不要在解压目录里放任何原版 exe/dll**。
2. **先完全退出正在运行的 FluidSIM**（否则文件被占用会写入失败）。
3. 双击 **`install_zh.bat`**，按提示粘贴你的 FluidSIM-P 安装目录路径（包含 `bin` 和 `dida` 的那个 `Pneumatic` 文件夹），回车即可。

安装器会自动完成：
1. 校验目标 `fl_sim_p.exe` 是否为已测试的原版版本（不一致会先提醒你确认，不会闷头改坏文件）；
2. 将原版文件复制到工具目录的 `backup\` 做原版备份（重复运行**不会**覆盖这份干净备份）；
3. 自动安装 `pefile`、`capstone` 依赖并执行全部汉化构建，直接写入你的安装目录；
4. 跑 SHA-256 字节级校验，看到 `ALL 8 OUTPUTS MATCH THE TESTED BASELINE BYTE-FOR-BYTE` 即成功。

也可以直接用命令行指定目录非交互运行：

```powershell
python easy_install.py --dir "D:\...\Pneumatic" --yes
```

**常见问题：**
- **提示没有写入权限**：目标装在 `C:\Program Files` 下时，右键「以管理员身份运行」命令提示符/PowerShell 后再执行 `python easy_install.py --dir "你的路径" --yes`。
- **如何还原原版英文界面**：`backup\bin\` 和 `backup\dida\` 里保存了你的原版文件，把它们复制回目标目录覆盖即可。
- **版本不完全一致**：目前哈希基线基于作者实测的 FluidSIM-P 版本；不同发行小版本的资源偏移可能不同，非交互模式下未加 `--force` 会在哈希不符时主动中止保护。

## 开发者：手动构建与环境变量

各脚本默认读写仓库同级的 `..\Pneumatic软件\Pneumatic\` 目录，也可以通过环境变量指向任意目录（`easy_install.py` 内部即通过它实现免固定目录）：

| 环境变量 | 作用 | 默认值 |
| :--- | :--- | :--- |
| `FLUIDSIM_BASE_DIR` | 目标 `Pneumatic` 目录（含 `bin` / `dida`） | `../Pneumatic软件/Pneumatic` |
| `FLUIDSIM_BACKUP_DIR` | 原版备份目录 | 仓库下 `backup/` |

```powershell
pip install -r requirements.txt
python build_all_zh.py
```

## 目录结构

```text
.
├── install_zh.bat               # Windows 双击入口（纯 ASCII，无编码问题）
├── easy_install.py              # 一键安装器：目录校验 + 原版备份 + 依赖安装 + 构建 + 权限处理
├── zh_paths.py                  # 统一目标/备份目录解析（支持环境变量覆盖）
├── build_all_zh.py              # 分步构建总入口
├── build_lang001.py             # 生成界面字符串表 lang001.bin
├── build_lang_map.py            # 生成元件库译名映射 lang_map.bin
├── patch_pe_resources.py        # 修改 EXE/DLL PE 资源与对话框布局
├── patch_anm_and_dida.py        # 汉化 ad_anm.dll 与 dida/tv.ind
├── fix_rsrc_vsize.py            # 修复 .rsrc VirtualSize 防止 LoadLibrary 0xC000007B
├── patch_font_yahei.py          # 注入微软雅黑字体与 .text 跳板优化
├── build_tooltip_search.py      # 注入 .srch 节实现元件库搜索栏
├── verify_expected_outputs.py   # 8 个关键产物的 SHA-256 字节级校验器
├── expected_outputs.json        # 校验基线清单
├── lang001_extracted.json       # 提取的界面词条数据
├── ad_anm_extracted.json        # 动画库词条数据
└── lang_map_raw.bin             # 元件库原始词条对照文本
```

技术细节（内存偏移、PE 节布局、回退逻辑与已知注意事项）：
- [汉化收尾与技术说明](docs/README_汉化收尾说明.md)
- [兼容性审查报告](docs/兼容性审查报告.md)

## 开源协议

本项目脚本与文档基于 [MIT License](LICENSE) 开源。Festo、FluidSIM 名称归 Festo 公司所有。
