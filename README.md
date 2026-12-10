# cMenu neo

> 基于经典 Obsidian 底部工具栏插件 **[cMenu](https://github.com/chetachiezikeuzor/cMenu-Plugin) v1.1.2**（原作者 [Chetachi](https://github.com/chetachiezikeuzor)）深度改造与现代化适配的增强版。  
> 已独立隔离插件 ID（`cmenu-neo`），**零外部 CSS 片段依赖、开箱即用、不与原版冲突**。

[English README](./README_EN.md) | [完整使用说明](./docs/使用说明-cMenu改造版.md) | [Releases 下载](https://github.com/SkyWanderD506/obsidian-cmenu-neo/releases)

> [!NOTE]
> **叠甲声明**：此项目全程由 **Gemini4Neon** 制作、修改、上传、发布，本人对技术问题一无所知，遇到技术疑问请直接询问 AI 🙏

---

## 为什么做 cMenu neo？

原版 cMenu 界面克制、响应极快，但已停更多年，在新版 Obsidian 中存在分屏定位错位、状态栏调高菜单失效、排序拖拽失灵以及按钮一多就占满底部等问题。

**`cMenu neo`** 保留了原版轻量顺手的气质，重点对**交互架构与现代 Obsidian 适配**做了深度重做：

---

## 核心特色

### 1. 命令、符号、模板——常用操作，折叠收纳
把平时最常用的操作都收进底部工具栏，按钮再多也不占地方：
- **同类按钮折叠收纳，鼠标一放就展开**：可以把相关按钮合进同一个图标下（右上角带 `◥` 小角标）。鼠标移上去自动展开一排子按钮；点一下主按钮还能**固定展开**，方便连续操作，再点一次收起。
- **一个窗口自由添加**：在设置页点 **`+ 添加按钮`**，可以做成**单个按钮**，也可以**多个按钮合一组**，涵盖三种常用内容：
  - **常用命令**：Obsidian 自带功能或任意第三方插件命令都能直接搜出来加入，也能把底部已有按钮合进同一组、自由改图标和调顺序。
  - **常用符号**：不用新建文件，直接输入符号（比如 `α`、`β`、`└`）就能做成快捷按钮，点一下直接打进笔记。
  - **常用模板（`.md`）**：在设置页选好「模板存放文件夹」后，可以选单个 `.md` 一键插入，也可以把多个模板或整个文件夹合进同一个按钮里（文件夹增删模板自动同步，子文件夹自动变二级菜单），支持 `{{selection}}`、`{{cursor}}`、`{{date}}`、`{{time}}`、`{{title}}`。

![底部工具栏与悬停/钉住二级子栏效果](./assets/01-toolbar-hover-group.png)

| 把多个 Obsidian 命令合到一个按钮 | 从命令库搜索加入任意命令 |
| :---: | :---: |
| ![合并多个命令](./assets/05-settings-group-modal.jpg) | ![搜索加入任意 Obsidian 命令](./assets/06-group-command-picker.jpg) |

| 直接填写常用符号做成快捷按钮组 | 组合多个 `.md` 模板或绑定整个模板文件夹 |
| :---: | :---: |
| ![添加常用符号按钮组](./assets/09-add-symbol-group.jpg) | ![绑定多个模板或文件夹](./assets/08-add-template-branch.jpg) |

### 2. 现代 Obsidian 底层体验重构
- **双栏 / 多窗格精准跟随居中**：修复原版在分屏视图下位置错乱的问题，工具栏始终精准居中贴合当前激活的编辑窗格。
- **右下角状态栏独立浮窗实时调高**：重写原版失效的菜单逻辑为独立 DOM 浮窗（`#cMenuStatusPopover`），支持 **0 延迟实时拖动滑块**调节工具栏离底高度，滑块填充色自动跟随主题强调色，并附带快捷添加/刷新/打开设置按钮。

![右下角状态栏独立浮窗实时调高](./assets/02-statusbar-height-popover.png)

- **多选合并、子项抽离与解散分组**：点设置页 **`多选合并`** 勾选已有同类按钮一键合并（支持点 `▸` 展开合并组单独勾选子项抽离建新组，原组仅剩 1 项自动降级为单按钮），并支持批量显示/隐藏、批量删除与在编辑窗一键 **`解散为单按钮`**。
- **历史回收站（含一键撤销）**：主列表删除、批量删除及编辑合并组时删掉的子项自动留存至 **`回收站`**（按内容去重，保留最近 40 条），支持搜索筛选、失效命令/丢失模板 `⚠` 检测，一键恢复回原位置并自动移出回收站，删除瞬间附带「撤销」轻提示。
- **全场景原生拖拽排序 + 全中文界面**：替换老旧失效的 SortableJS，**主列表与合并组内部统一支持 `⋮⋮` 手柄直接拖拽排序**（含图标预览、序号与插入线）；设置项、提示与默认命令名全面汉化，并支持自定义高亮色板。

| 基础设置、高亮色板、模板文件夹与 `+ 添加按钮` | 原生拖拽排序（实时插入线）与按钮列表 |
| :---: | :---: |
| ![基础设置页](./assets/04-settings-basic.jpg) | ![原生拖拽排序列表](./assets/07-settings-drag-reorder.jpg) |

| 多选合并与展开子项抽离（同类防呆 + 实时显隐开关） | 历史回收站（搜索/筛选/恢复原位） |
| :---: | :---: |
| ![多选合并与展开子项抽离](./assets/10-multi-select-merge.jpg) | ![历史回收站](./assets/11-deleted-history-bin.jpg) |

![合并组内部拖拽排序与一键解散为单按钮](./assets/12-group-drag-dissolve.jpg)

### 3. 开箱即用的内置增强
- **内置「分支与对比」卡片（零外部 CSS 依赖）**：内置 5 种可多级向右横向展开的排版样式与定制图标，无需额外配置 CSS 片段：
  - `[!mind]` 圆角曲线分支（支持多级横向级联展开）
  - `[!branch]` 直角折线分支（支持多级横向级联展开）
  - `[!fork]` 尖角 `<` 射线分叉（2~5 条自动切换放射线）
  - `[!brace]` 大括号 `{` 分支
  - `[!compare]` 多列并排对比卡片

![内置多种分支与对比卡片效果总览](./assets/03-branch-styles-overview.png)

- **波浪线、竖折定制图标与高亮颜色自定义**：内置波浪线命令（`wavy-glyph`）与竖折矢量图标（`corner-glyph`），设置页提供自定义取色器 + 柔和预设色板，一键全局更改高亮颜色。

---

## 安装方式

### 方式一：使用 BRAT 一键安装（推荐，支持后续自动更新）
1. 在 Obsidian 第三方插件市场安装并启用 **BRAT**（Beta Reviewers Auto-Tester）。
2. 打开 BRAT 设置 → 点击 **Add Beta plugin**。
3. 输入本仓库地址：
   ```text
   https://github.com/SkyWanderD506/obsidian-cmenu-neo
   ```
4. 点击 **Add Plugin**，随后在 Obsidian「第三方插件」中开启 **`cMenu neo`** 即可。

### 方式二：手动下载安装（30 秒搞定）
1. 前往 [Releases 页面](https://github.com/SkyWanderD506/obsidian-cmenu-neo/releases) 下载最新版的 `cMenu-neo-1.2.2.zip` 并解压。
2. 将解压后的 `cmenu-neo` 文件夹复制到你的 Obsidian 库目录：
   ```text
   <你的 Obsidian 库>\.obsidian\plugins\cmenu-neo
   ```
3. 打开 Obsidian → **设置 → 第三方插件** → 点击刷新按钮 → 开启 **`cMenu neo`**。

> 如此前安装过原版 `cMenu`，建议关闭原版以免底部同时出现两条工具栏。

---

## 源码与重建说明（MPL-2.0 合规）

本仓库在 `scripts/` 目录下完整公开了全部改造逻辑的幂等补丁脚本：
- `scripts/patch_cmenu.py`：隔离 ID（`cmenu-neo`）、双栏单窗格挂载修复、全中文汉化、文件夹驱动模板引擎。
- `scripts/patch_cmenu_groups.py`：悬停/钉住命令分组、状态栏独立实时调高浮窗、原生拖拽排序、波浪线与高亮色、5 种内置分支与对比样式及定制 SVG 图标。

如需从原版 `cMenu v1.1.2` 重新构建，依次对原版插件目录执行：
```bash
python scripts/patch_cmenu.py --plugin-dir <cmenu-neo目录> --isolate --zh
python scripts/patch_cmenu_groups.py --plugin-dir <cmenu-neo目录>
```

---

## 致谢与开源协议

- 原版插件 **[cMenu](https://github.com/chetachiezikeuzor/cMenu-Plugin)** 由 **[Chetachi](https://github.com/chetachiezikeuzor)** 创作。
- **`cMenu neo`** 由 **[SkyWanderD506](https://github.com/SkyWanderD506)**（借助 Gemini Neon）在原版基础上适配与增强改造。
- 本项目严格遵循原仓库的 **[Mozilla Public License 2.0 (MPL-2.0)](./LICENSE)** 开源协议发布。
