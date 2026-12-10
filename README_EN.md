# cMenu neo

> A modernized, deeply enhanced derivative of the classic Obsidian toolbar plugin **[cMenu](https://github.com/chetachiezikeuzor/cMenu-Plugin) v1.1.2** (originally created by [Chetachi](https://github.com/chetachiezikeuzor)).  
> Isolated under its own plugin ID (`cmenu-neo`) — **zero external CSS snippet dependencies, out-of-the-box ready, and conflict-free with the original plugin**.

[中文说明 (Chinese README)](./README.md) | [Releases](https://github.com/SkyWanderD506/obsidian-cmenu-neo/releases)

> [!NOTE]
> **Disclaimer**: This project was entirely created, modified, uploaded, and published by **Gemini4Neon**. I know nothing about technical issues—if you have any questions, please ask an AI 🙏

---

## Highlights

### 1. Commands, Symbols & Templates — Everyday Actions, Folded Neatly
Pack all your frequent actions into the bottom toolbar without cluttering your screen:
- **Fold similar buttons together, expand on hover**: Group related buttons under one icon (marked with a subtle `◥` corner). Hover to expand the horizontal subbar, or click once to **keep it pinned open** for repeated use; click again to close.
- **One `+ Add Button` window for everything**: Create a **single button** or **merge multiple buttons into one**, covering three everyday needs:
  - **Frequent commands**: Search and add built-in Obsidian commands or any third-party plugin command, pull existing buttons into a group, and customize icons or order.
  - **Frequent symbols**: Type characters directly (e.g. `α`, `β`, `└`) without creating template files — click to insert right at the cursor.
  - **Frequent templates (`.md`)**: Pick your Template Folder once in Settings, then bind a single `.md` file, combine multiple templates, or sync an entire folder (with `{{selection}}`, `{{cursor}}`, `{{date}}`, `{{time}}`, `{{title}}`).

![Toolbar and Hover/Pin Command Group Subbar](./assets/01-toolbar-hover-group.png)

| Group Multiple Obsidian Commands | Search & Add Any Command |
| :---: | :---: |
| ![Merge Commands](./assets/05-settings-group-modal.jpg) | ![Command Picker](./assets/06-group-command-picker.jpg) |

| Direct Symbol Buttons (No Files Needed) | Combine `.md` Templates or Sync a Folder |
| :---: | :---: |
| ![Symbol Group Modal](./assets/09-add-symbol-group.jpg) | ![Template Group Modal](./assets/08-add-template-branch.jpg) |

### 2. Modern Obsidian Fixes & UX Overhaul
- **Multi-pane / Split-view centering**: Fixes broken positioning in split panes — the toolbar now follows and centers accurately inside the active editor leaf.
- **Real-time Status Bar height popover**: Rebuilt the broken legacy status bar menu as an independent DOM popover (`#cMenuStatusPopover`) with **zero-latency slider dragging**, accent-color sync, and quick action buttons.

![Real-time Status Bar Height Popover](./assets/02-statusbar-height-popover.png)

- **Multi-select Merge, Sub-item Extraction & Dissolve**: Toggle **Multi-select Merge** in Settings to check existing same-type buttons and merge them in one click — expand any group (`▸`) to pick individual sub-items into a new group (source groups left with 1 item automatically downgrade back to a single button), plus live batch show/hide, batch delete, and one-click **Dissolve Group**.
- **Deleted History Recycle Bin (with Undo)**: Deleted top-level buttons, batch deletions, and removed group sub-items are automatically preserved in the **Recycle Bin** (deduplicated, up to 40 items) with search/type filters, missing-command/template `⚠` checks, instant Undo notice, and one-click restore back to the original position.
- **Unified Native Drag-and-Drop Reordering**: Replaced the outdated SortableJS implementation with native `⋮⋮` drag-and-drop across both the main button list and inside merged groups, along with full Chinese UI localization and custom highlight color presets.

| Basic Settings, Highlight Palette, Template Folder & `+ Add Button` | Native Drag-and-Drop Reordering |
| :---: | :---: |
| ![Basic Settings](./assets/04-settings-basic.jpg) | ![Drag Reorder](./assets/07-settings-drag-reorder.jpg) |

| Multi-select Merge & Sub-item Extraction | Deleted History Recycle Bin |
| :---: | :---: |
| ![Multi-select Merge & Sub-item Extraction](./assets/10-multi-select-merge.jpg) | ![Deleted History Recycle Bin](./assets/11-deleted-history-bin.jpg) |

![In-group Drag Reordering & One-click Dissolve](./assets/12-group-drag-dissolve.jpg)

### 3. Built-in Enhancements (Ready Out of the Box)
- **Built-in "Branch & Compare" Group (zero external CSS required)**: 5 custom callout styles (`[!mind]`, `[!branch]`, `[!fork]`, `[!brace]`, `[!compare]`) with multi-level horizontal cascading expansion and custom SVG icons.

![Built-in Branch and Compare Callout Styles](./assets/03-branch-styles-overview.png)

- **Wavy underline, custom corner icon & highlight palette**: Built-in wavy underline command (`wavy-glyph`), custom `corner-glyph` (`└`) SVG icon, plus a live highlight color picker and soft presets in Settings.

---

## Installation

### Option 1: Install via BRAT (Recommended)
1. Install and enable **BRAT** from Obsidian Community Plugins.
2. Open BRAT settings → **Add Beta plugin**.
3. Enter:
   ```text
   https://github.com/SkyWanderD506/obsidian-cmenu-neo
   ```
4. Enable **`cMenu neo`** in Obsidian Settings → Community Plugins.

### Option 2: Manual Installation
1. Download `cMenu-neo-1.2.2.zip` from [Releases](https://github.com/SkyWanderD506/obsidian-cmenu-neo/releases) and extract it.
2. Copy the `cmenu-neo` folder into `<Your Vault>/.obsidian/plugins/cmenu-neo`.
3. Reload plugins in Obsidian Settings and enable **`cMenu neo`**.

---

## Credits & License

- Original **[cMenu](https://github.com/chetachiezikeuzor/cMenu-Plugin)** created by **[Chetachi](https://github.com/chetachiezikeuzor)**.
- **`cMenu neo`** adapted and enhanced by **[SkyWanderD506](https://github.com/SkyWanderD506)** (with Gemini Neon).
- Licensed under the **[Mozilla Public License 2.0 (MPL-2.0)](./LICENSE)** in compliance with the upstream repository.
