# FluidSIM-P 简体中文汉化与增强工具

面向 Festo **FluidSIM-P** 的可复现简体中文汉化构建工具链，包含界面/元件库汉化、PE 资源与对话框布局修正、**微软雅黑字体清晰度优化**以及**元件库实时搜索栏增强**。

> [!IMPORTANT]
> **版权声明**：本仓库仅开源作者编写的汉化构建脚本、词条映射、二进制补丁逻辑与技术文档，**不包含任何受版权保护的 Festo FluidSIM 原版程序文件（`.exe` / `.dll` / 原版资源）**。使用前请自备原版软件。

## 主要特性

- **全量简体中文本地化**：
  - 生成界面与提示字符串表（`lang001.bin`）及元件库译名映射（`lang_map.bin`）。
  - 汉化主程序与配套 DLL 的 PE 对话框/菜单/字串资源，并固化 21 个对话框模板的控件几何布局调整，避免中文文本截断。
  - 修复 DBCS（GBK）长标签截断与双字节字符劈断问题。
- **元件库微软雅黑字体优化**：
  - 仅针对元件库通用字体构建函数（VA `0x4A9F80`）的回退分支切换为 `Microsoft YaHei`，并通过 `.text` 跳板精准调整图注（`h=12, wt=700`）与分类标题（`h=16, wt=700`）度量，改善低分辨率单色位图下的中文笔画发虚问题，同时不牵连其它默认界面字体。
- **元件库实时搜索栏与提示增强**：
  - 在可执行文件末尾追加 `.srch` 节，为元件库面板增加「搜索:」输入框与「清空」按钮（支持 `Ctrl+F` 全局聚焦、50 ms 防抖、回车立即过滤、ASCII 忽略大小写与 GBK 安全子串匹配，同时兼容原始名称与中文译名）。
- **逐字节构建校验**：
  - 构建末尾自动运行 `verify_expected_outputs.py`，对照 `expected_outputs.json` 校验 8 个关键产物的字节数与 SHA-256。

## 效果对比

![字体与搜索栏优化前后对比](docs/images/opt_before_after.png)

## 目录结构

```text
.
├── build_all_zh.py              # 一键重建入口（按顺序执行下列步骤）
├── build_lang001.py             # 生成界面字符串表 lang001.bin
├── build_lang_map.py            # 生成元件库译名映射 lang_map.bin
├── patch_pe_resources.py        # 修改 EXE/DLL PE 资源与对话框布局
├── patch_anm_and_dida.py        # 汉化 ad_anm.dll 与 dida/tv.ind
├── fix_rsrc_vsize.py            # 修复 .rsrc VirtualSize 防止 LoadLibrary 失败
├── patch_font_yahei.py          # 注入微软雅黑字体与 .text 跳板优化
├── build_tooltip_search.py      # 注入 .srch 节实现元件库搜索栏与提示增强
├── verify_expected_outputs.py   # 8 个关键产物的 SHA-256 字节级校验器
├── expected_outputs.json        # 校验基线清单
├── lang001_extracted.json       # 提取的原始界面词条数据
├── pos_attributes_manifest.json # 元件目录属性清单
├── requirements.txt             # Python 依赖
└── docs/
    ├── README_汉化收尾说明.md   # 详细补丁地址、偏移与维护说明
    ├── 兼容性审查报告.md        # 兼容性审查与验证记录
    └── images/                  # 效果对比截图
```

## 环境要求

- Windows 10 / 11（实测环境：Windows 11 家庭中文版 96 DPI，系统需已安装微软雅黑字体）
- Python 3.10+

安装依赖：

```powershell
pip install -r requirements.txt
```

## 使用方法

1. 将原版 FluidSIM-P 目录放置于本仓库上一级目录的 `Pneumatic软件\Pneumatic\` 下（即与仓库目录同级的 `..\Pneumatic软件\Pneumatic\`）。
2. 在仓库根目录下准备 `backup\` 目录，放入未修改的原版输入文件（对应 `backup\bin\`、`backup\dida\` 及搜索补丁基线文件）。
3. 运行全量构建：

```powershell
python build_all_zh.py
```

全部步骤返回 `0`，且末尾校验器输出 `MATCH THE TESTED BASELINE BYTE-FOR-BYTE` 即表示构建成功。

更多技术细节（内存偏移、PE 节布局、回退逻辑与已知注意事项）请参阅：
- [汉化收尾与技术说明](docs/README_汉化收尾说明.md)
- [兼容性审查报告](docs/兼容性审查报告.md)

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。
