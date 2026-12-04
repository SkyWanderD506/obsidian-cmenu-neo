# cMenu neo

> A modernized, deeply enhanced derivative of the classic Obsidian toolbar plugin **[cMenu](https://github.com/chetachiezikeuzor/cMenu-Plugin) v1.1.2** (originally created by [Chetachi](https://github.com/chetachiezikeuzor)).  
> Isolated under its own plugin ID (`cmenu-neo`) — **zero external CSS snippet dependencies, out-of-the-box ready, and conflict-free with the original plugin**.

[中文说明 (Chinese README)](./README.md) | [Releases](https://github.com/SkyWander506/obsidian-cmenu-neo/releases)

> [!NOTE]
> **Disclaimer**: This project was entirely created, modified, uploaded, and published by **Gemini4Neon**. I know nothing about technical issues—if you have any questions, please ask an AI 🙏

---

## Highlights

### 1. Customizable Command Groups + Hover / Click-to-Pin Subbar (Signature Feature)
Keep your bottom toolbar ultra-clean while packing dozens of frequent actions:
- **Group any Obsidian command**: Combine built-in formatting actions or commands from **any third-party plugin** under a single toolbar icon (marked with a subtle `◥` corner badge).
- **Dual-state interaction**: Hover to pop out the subbar; click once to **pin it open** for rapid multi-click editing, click again to dismiss.
- **Full visual management**: Pull existing main-bar commands into groups, reorder sub-items, eject back to the main bar, or add commands directly from Obsidian's command palette inside Settings.

![Toolbar and Hover/Pin Command Group Subbar](./assets/01-toolbar-hover-group.png)

| Command Group Management Modal | Add Any Obsidian Command to a Group |
| :---: | :---: |
| ![Edit Command Group](./assets/05-settings-group-modal.jpg) | ![Command Picker](./assets/06-group-command-picker.jpg) |

### 2. Modern Obsidian Fixes & UX Overhaul
- **Multi-pane / Split-view centering**: Fixes broken positioning in split panes — the toolbar now follows and centers accurately inside the active editor leaf.
- **Real-time Status Bar height popover**: Rebuilt the broken legacy status bar menu as an independent DOM popover (`#cMenuStatusPopover`) with **zero-latency slider dragging**, accent-color sync, and quick action buttons.

![Real-time Status Bar Height Popover](./assets/02-statusbar-height-popover.png)

- **Native Drag-and-Drop reordering**: Replaced the outdated SortableJS implementation with native drag-and-drop plus `↑`/`↓` buttons, along with full Chinese UI localization and custom highlight color presets.

| Basic Settings & Custom Highlight Palette | Native Drag-and-Drop Reordering |
| :---: | :---: |
| ![Basic Settings](./assets/04-settings-basic.jpg) | ![Drag Reorder](./assets/07-settings-drag-reorder.jpg) |

### 3. Built-in Enhancements (Ready Out of the Box)
- **Folder-driven Template Branch menus**: Bind any vault folder to a toolbar button; `.md` files become live menu items and subfolders become nested submenus (supports `{{selection}}`, `{{cursor}}`, `{{date}}`, `{{time}}`, `{{title}}`).

![Add Template Branch Modal](./assets/08-add-template-branch.jpg)

- **Built-in "Branch & Compare" Group (zero external CSS required)**: 5 custom callout styles (`[!mind]`, `[!branch]`, `[!fork]`, `[!brace]`, `[!compare]`) with multi-level horizontal cascading expansion and custom SVG icons.

![Built-in Branch and Compare Callout Styles](./assets/03-branch-styles-overview.png)

- **Wavy underline & custom highlight color**: Built-in wavy underline command (`wavy-glyph`) plus a live highlight color picker and soft presets in Settings.

---

## Installation

### Option 1: Install via BRAT (Recommended)
1. Install and enable **BRAT** from Obsidian Community Plugins.
2. Open BRAT settings → **Add Beta plugin**.
3. Enter:
   ```text
   https://github.com/SkyWander506/obsidian-cmenu-neo
   ```
4. Enable **`cMenu neo`** in Obsidian Settings → Community Plugins.

### Option 2: Manual Installation
1. Download `cMenu-neo-1.2.0.zip` from [Releases](https://github.com/SkyWander506/obsidian-cmenu-neo/releases) and extract it.
2. Copy the `cmenu-neo` folder into `<Your Vault>/.obsidian/plugins/cmenu-neo`.
3. Reload plugins in Obsidian Settings and enable **`cMenu neo`**.

---

## Credits & License

- Original **[cMenu](https://github.com/chetachiezikeuzor/cMenu-Plugin)** created by **[Chetachi](https://github.com/chetachiezikeuzor)**.
- **`cMenu neo`** adapted and enhanced by **[SkyWander506](https://github.com/SkyWander506)** (with Gemini Neon).
- Licensed under the **[Mozilla Public License 2.0 (MPL-2.0)](./LICENSE)** in compliance with the upstream repository.
