# FluidSIM-P 简体中文汉化与字体优化说明

更新时间：2026-12-18（重建一致性与微软雅黑可读性优化）

## 当前状态

- 当前安装版：`..\Pneumatic软件\Pneumatic\bin\fl_sim_p.exe`。
- 从原始备份干净重建，8 个关键产物与当前安装版**逐字节一致**；`python build_all_zh.py` 末尾会调用 `verify_expected_outputs.py`，任何漂移都会使构建返回非零。
- 构建基线哈希记录在 `expected_outputs.json`。有意修改汉化内容或补丁后，先实机测试新产物，再更新该清单。
- 字体优化前完整备份：`pre_optimize_20261218\`（6 个脚本/文档与整个 `bin`）。搜索版优化前备份：`pre_search_optimize_20261218\`。原始资源备份仍在 `backup\bin\`、`backup\dida\`；搜索补丁的已验证输入基线是 `backup\fl_sim_p.exe.before_search_patch`。

## 微软雅黑优化（2026-12-18）

### 只改真正控制元件库的字族引用

运行时追踪确认：元件库图注和分类标题由通用字体构建函数（VA `0x4A9F80`）创建。其非俄语回退分支的 Arial 引用位于文件偏移 `0x0AA164`，现在单独改为 `Microsoft YaHei`；新字族字符串放在 `.rsrc` 数据末尾的零填充区，当前 VA 为 `0x7112C0`。

其余三处原 Arial 引用保持不动：

| 文件偏移 | 用途 | 状态 |
|---|---|---|
| `0x04B622` | 另一字体模板的默认回退 | 保持 Arial |
| `0x091C86` | 独立 `CreateFontA(h=15, wt=400)` | 保持 Arial |
| `0x091CD4` | 独立 `CreateFontA(h=15, wt=700)` | 保持 Arial |

隔离测试中仅修改 `0x0AA164` 与本轮新增跳板即可重现最终界面；保留三处原样可避免牵连其它默认界面字体。

### 仅调整两类请求的 GDI 度量

字体构建函数入口 `0x4A9F80` 的前 5 字节改为跳转到 `.text` 可执行页尾零填充区的 69 字节跳板（RVA/VA `0x1A2C00` / `0x5A2C00`）。跳板执行被替换的原指令后回到 `0x4A9F85`。规则：

| 原请求（仅非俄语回退且未指定自定义字体） | 调整 | 原因 |
|---|---|---|
| 图注 `h=12, wt=400` | `wt=700` | GDI 选择真正的微软雅黑粗体字形；其 8 像素中文步进宽度与原常规体一致，不增加截断，同时明显改善单色笔画发虚 |
| 分类标题 `h=14, wt=700` | `h=16, wt=700` | 分类标题略放大，仍能完整放入原标题栏 |
| 其它高度/字重、`[0x5C8FEC]==7` 的俄语分支、传入自定义字体名的请求 | 原样通过 | 保持其它界面、图标内部字形和旧分支行为 |

未采用的方案：`Microsoft YaHei UI` 在相同 GDI 请求下输出与原雅黑逐像素相同；把 `ANTIALIASED_QUALITY/CLEARTYPE_QUALITY` 写入这些字体的 LOGFONT 也未改变元件库位图输出。全局放大或全局加粗会影响图标内的数字/符号，故未采用。

兼容回退：正常分支依赖系统已安装微软雅黑；字体缺失时 GDI 回退到 Arial，恢复原版外观。当前 Windows 11 家庭中文版 10.0.26200（96 DPI）已实测；Windows XP、精简 WinPE、Wine 等旧/精简环境未实机验证。俄语分支仍使用原 `Arial Cyr` 回退串。

## 重建一致性与本轮同步

安装版曾包含脚本没有生成的成品级调整；本轮已回写到生成源：

- `build_lang_map.py`：同步安装版 86 条 `BLOCK_ZH` 译名，并保留最后一个合成条目“通用 I/O”无尾随制表符的细节；生成 `lang_map.bin` 25425 字节。
- `build_lang001.py`：同步安装版 8 条 `LANG001_ZH` 字符串（时间单位统一为 `s`、`脉冲/s` 等）；生成 `lang001.bin` 30814 字节。
- `patch_pe_resources.py`：新增 `PE_TRANS.update` 的 10 条对话框译文；把 19 个 EXE 对话框及 `ad_dsd.dll` ID 144、`fdezopc.dll` ID 130 的控件几何修订固化为 `DIALOG_LAYOUT_OVERRIDES`；修正 `.data` 错误格式串为安装版顺序“模块 %d%03d 错误代码 %ld|%s”。
- `patch_font_yahei.py`：改为只改 `0x0AA164` 并写入上述 `.text` 跳板；重复执行会识别已优化版本并直接返回。
- `verify_expected_outputs.py` + `expected_outputs.json`：8 个关键产物的字节数与 SHA-256 门禁。

字体版基线 `fl_sim_p.exe`：2482176 字节，SHA-256 `5692b7fe8c5f7c5c41d00b9081c0a19ad64243b041b88577903b4c9e77c5176a`。加入下述搜索栏后的当前 `fl_sim_p.exe`：2486272 字节，SHA-256 `5aeaaf0e516e1d5a0a5ea5b6aad468906518234b7c233a947c0e2a1a8f8e71cb`。

## 搜索栏与提示增强（2026-12-18 后续优化）

- `build_tooltip_search.py` 在字体版基线上追加 `.srch` 节（VA `0x71A000`、文件偏移 `0x25E000`、代码 3158 字节），提供“搜索:”标签、输入框（ID `0x7701`）、“清空”按钮（ID `0x7702`）、50 ms 防抖过滤、回车立即生效、ASCII 忽略大小写、GBK 安全子串匹配，以及原有标签提示开关。
- 已把搜索构建接入 `build_all_zh.py`，排在 `patch_font_yahei.py` 之后、`verify_expected_outputs.py` 之前；`expected_outputs.json` 的 EXE 大小/哈希已更新。连续两次完整重建均通过 8 个产物的字节级校验。
- `build_tooltip_search.py` 改为相对脚本目录解析路径，并支持 `FLUIDSIM_TARGET_EXE`、`FLUIDSIM_SEARCH_BACKUP` 环境变量供隔离测试。输入基线必须匹配 SHA-256 `5692b7…176a`，缺失备份时只在目标正好是该基线时才创建备份，避免把已打补丁程序误存为基线。
- 原 Esc 清空路径会让随后全量重排落入紧凑五列结果布局并出现横向滚动条。优化版不再拦截 VK_ESCAPE，Esc 交回原程序默认处理，不再充当清空快捷键；清空请使用“清空”按钮。实际按钮清空与重新搜索均能恢复原四列布局。
- 搜索缓冲从 132 字节扩大到 516 字节，`GetWindowTextA` 上限从 128 提高到 512，避免长查询在双字节 GBK 字符中间被截断。
- 匹配同时检查原始 `sh` 名称和译文名称，所以 `dde` 也会命中原始名含 `Ladder` 的梯形图元件（子串 `dde`）；这不是越界或误判。

已知非阻塞项：`.srch` 为代码与可变全局数据同节，带 `EXECUTE|READ|WRITE` 属性，`pefile` 会报告 RWX 可疑节警告，部分杀毒软件可能因此提高启发式拦截概率；无匹配时页面为空白，没有额外“无结果”提示。当前 Windows 11 实机运行正常。高 DPI、旧系统及悬停提示视觉验收未覆盖。

## 原有文本显示修复（保留）

- `fl_sim_p.exe` `.text`：`0x532AE6` 的语言判断改为接受槽 `001`，长标签截断走 DBCS 安全分支，省略号用 `...`；`0x543E50` 改为 GBK 首字节成对扫描，避免劈断尾字节落在 `0x40..0x7E` 的汉字。
- 未修改 `0x5329F0`（该分支在本旧程序中会触发“严重错误 错误代码 98”）。
- 折叠栏标题中文来自各 `sym\**\pos.txt` 的 `DESCR`；若退回英文目录名，先检查对应隐藏 `pos.txt` 是否完整，再重启程序。
- 测试前状态备份在 `pos_backup_current\`；旧恢复提示文件移动在 `recovery_saved\`、`recovery_backup\`、`recovery_backup2\`。

## 重建与验证

```powershell
cd "D:\液压与气压\汉化工具"
python build_all_zh.py
```

顺序：`build_lang001.py` → `build_lang_map.py` → `patch_pe_resources.py` → `patch_anm_and_dida.py` → `fix_rsrc_vsize.py` → `patch_font_yahei.py` → `build_tooltip_search.py` → `verify_expected_outputs.py`。

全部步骤返回 0，且校验器报告 8 个产物 `MATCH THE TESTED BASELINE BYTE-FOR-BYTE` 才算成功。单独检查安装版：

```powershell
python verify_expected_outputs.py
```

## 本轮实机与隔离验证

- 当前安装脚本的干净重建结果与优化后的隔离实机版本 SHA-256 一致；紧接着重复构建仍得到相同哈希。
- 静态优化版冷启动进入组件库，Frida 记录到 `CreateFontIndirectA(h=16, wt=700)`（标题）与 `CreateFontIndirectA(h=12, wt=700)`（图注）；其它请求保持原始高度/字重；界面与运行时调参最终候选逐像素一致。
- 字体优化前后同一环境、无文档的完整截图与放大对照保存在 `..\tools\traces\opt_zoom_lab_base.png`、`opt_zoom_combo_b16.png`；并排对比图见 `..\tools\traces\opt_before_after.png`，正式安装版最终截图为 `..\tools\traces\opt_final_installed.png`。
- 回归曾打开示例文档与“查找元件”对话框；该对话框列表在字体补丁前已采用原版紧凑行距，本轮未改其字体或尺寸资源。
