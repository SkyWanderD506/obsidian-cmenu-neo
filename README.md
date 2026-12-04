# cMenu neo

> 基于经典 Obsidian 底部工具栏插件 **[cMenu](https://github.com/chetachiezikeuzor/cMenu-Plugin) v1.1.2**（原作者 [Chetachi](https://github.com/chetachiezikeuzor)）深度改造与现代化适配的增强版。  
> 已独立隔离插件 ID（`cmenu-neo`），**零外部 CSS 片段依赖、开箱即用、不与原版冲突**。

[English README](./README_EN.md) | [完整使用说明](./docs/使用说明-cMenu改造版.md) | [Releases 下载](https://github.com/SkyWander506/obsidian-cmenu-neo/releases)

> [!NOTE]
> **叠甲声明**：此项目全程由 **Gemini4Neon** 制作、修改、上传、发布，本人对技术问题一无所知，遇到技术疑问请直接询问 AI 🙏

---

## 为什么做 cMenu neo？

原版 cMenu 界面克制、响应极快，但已停更多年，在新版 Obsidian 中存在分屏定位错位、状态栏调高菜单失效、排序拖拽失灵以及按钮一多就占满底部等问题。

**`cMenu neo`** 保留了原版轻量顺手的气质，重点对**交互架构与现代 Obsidian 适配**做了深度重做：

---

## 核心特色

### 1. 自由合并命令分组 +「悬停展开 / 点击钉住」双态子栏（核心亮点）
彻底解决“工具栏按钮越加越多、既占屏又难找”的痛点：
- **任意命令自由合并**：无论是 Obsidian 原生命令、内置格式命令，还是你安装的**任何第三方插件命令**，都可以自由归组到一个图标按钮下（右上角带有极简 `◥` 角标）。
- **悬停展开 + 点击钉住**：鼠标移到分组图标上即刻弹出二级子栏；点击分组图标可**钉住常驻**，方便连续操作，再次点击或点击空白处收起。
- **可视化全自由管理**：在设置页的分组弹窗中，可直接从 Obsidian 命令库搜索添加、将主栏已有按钮一键收入分组、组内上下调序、或随时移回主栏。

![底部工具栏与悬停/钉住二级子栏效果](./assets/01-toolbar-hover-group.png)

| 命令分组可视化管理（主栏移入 / 组内排序 / 移出） | 从 Obsidian 命令库搜索任意命令加入分组 |
| :---: | :---: |
| ![编辑命令分组弹窗](./assets/05-settings-group-modal.jpg) | ![搜索加入任意 Obsidian 命令](./assets/06-group-command-picker.jpg) |

### 2. 现代 Obsidian 底层体验重构
- **双栏 / 多窗格精准跟随居中**：修复原版在分屏视图下位置错乱的问题，工具栏始终精准居中贴合当前激活的编辑窗格。
- **右下角状态栏独立浮窗实时调高**：重写原版失效的菜单逻辑为独立 DOM 浮窗（`#cMenuStatusPopover`），支持 **0 延迟实时拖动滑块**调节工具栏离底高度，滑块填充色自动跟随主题强调色，并附带快捷添加/刷新/打开设置按钮。

![右下角状态栏独立浮窗实时调高](./assets/02-statusbar-height-popover.png)

- **原生拖拽排序 + 全中文界面**：替换老旧失效的 SortableJS 为原生拖拽排序（含 `⋮⋮` 手柄、图标预览、序号与蓝色插入线）+ `↑`/`↓` 按钮；设置项、提示与默认命令名全面汉化，并支持自定义高亮色板。

| 基础设置与自定义高亮色板 | 原生拖拽排序（实时插入线）与分组列表 |
| :---: | :---: |
| ![基础设置页](./assets/04-settings-basic.jpg) | ![原生拖拽排序列表](./assets/07-settings-drag-reorder.jpg) |

### 3. 开箱即用的内置增强（分组与扩展的典型示范）
- **文件夹驱动动态模板菜单**：在设置页点击 `+ 模板分支` 绑定库内任意文件夹（默认 `模板`），其中的 `.md` 文件实时生成菜单项，**子文件夹自动变为二级子菜单**；支持 `{{selection}}`（包裹选中文本）、`{{cursor}}`（插入后光标落点）、`{{date}}`、`{{time}}`、`{{title}}`。

![添加模板分支入口弹窗](./assets/08-add-template-branch.jpg)

- **内置「分支与对比」命令分组（零外部 CSS 依赖）**：内置 5 种可多级向右横向展开的排版组件与定制图标，无需额外配置 CSS 片段：
  - `[!mind]` 圆角曲线分支（支持多级横向级联展开）
  - `[!branch]` 直角折线分支（支持多级横向级联展开）
  - `[!fork]` 尖角 `<` 射线分叉（2~5 条自动切换放射线）
  - `[!brace]` 大括号 `{` 分支
  - `[!compare]` 多列并排对比卡片

![内置多种分支与对比卡片效果总览](./assets/03-branch-styles-overview.png)

- **波浪线与高亮颜色自定义**：内置波浪线命令（大写 `W` + 波浪线图标），设置页提供自定义取色器 + 柔和预设色板，一键全局更改高亮颜色。

---

## 安装方式

### 方式一：使用 BRAT 一键安装（推荐，支持后续自动更新）
1. 在 Obsidian 第三方插件市场安装并启用 **BRAT**（Beta Reviewers Auto-Tester）。
2. 打开 BRAT 设置 → 点击 **Add Beta plugin**。
3. 输入本仓库地址：
   ```text
   https://github.com/SkyWander506/obsidian-cmenu-neo
   ```
4. 点击 **Add Plugin**，随后在 Obsidian「第三方插件」中开启 **`cMenu neo`** 即可。

### 方式二：手动下载安装（30 秒搞定）
1. 前往 [Releases 页面](https://github.com/SkyWander506/obsidian-cmenu-neo/releases) 下载最新版的 `cMenu-neo-1.2.0.zip` 并解压。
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
- **`cMenu neo`** 由 **[SkyWander506](https://github.com/SkyWander506)**（借助 Gemini Neon）在原版基础上适配与增强改造。
- 本项目严格遵循原仓库的 **[Mozilla Public License 2.0 (MPL-2.0)](./LICENSE)** 开源协议发布。
