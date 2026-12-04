"""Idempotent patch script for cMenu v1.1.2 -> cMenu neo (cmenu-neo).

Features added:
1. Per-item show/hide toggle on every command & branch entry (live refresh).
2. Free add / edit / delete / drag-reorder of "Template Branch" entries in settings:
   - Custom name, Lucide/Obsidian icon, bound vault folder (default "模板"), max items limit.
3. Clicking a branch button on the bottom cMenu bar opens a native Obsidian Menu above it:
   - Reads .md files live from the bound folder (subfolders become nested submenus).
   - Supports {{selection}} wrapping, {{cursor}} positioning, {{date}}, {{time}}, {{title}}.
4. Safe local isolation as "cmenu-neo" with automatic migration of hardcoded
   "cmenu-plugin:" and legacy "cmenu-plugin-local:" command IDs in DEFAULT_SETTINGS and existing data.json.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

PATCH_MARKER = "/* CMENU_LOCAL_BRANCH_PATCH_V1 */"
ZH_PATCH_MARKER = "/* CMENU_LOCAL_ZH_PATCH_V1 */"
MOUNT_FIX_MARKER = "/* CMENU_LOCAL_MOUNT_FIX_V1 */"

ZH_DEFAULT_NAMES = {
    "cMenu: Toggle bold": "加粗",
    "cMenu: Toggle italics": "斜体",
    "cMenu: Toggle strikethrough": "删除线",
    "cMenu: Toggle underline": "下划线",
    "cMenu: Toggle superscript": "上标",
    "cMenu: Toggle subscript": "下标",
    "cMenu: Toggle code": "行内代码",
    "cMenu: Toggle codeblock": "代码块",
    "cMenu: Toggle blockquote": "引用块",
}

ZH_REPLACEMENTS: list[tuple[str, str, str]] = [
    ("icon_picker_placeholder", 'this.setPlaceholder("Choose an icon");', 'this.setPlaceholder("搜索并选择一个图标...");'),
    ("cmd_picker_placeholder", 'this.setPlaceholder("Choose a command");', 'this.setPlaceholder("搜索并选择一个命令...");'),
    ("settings_h1", 'containerEl.createEl("h1", { text: "cMenu" });', 'containerEl.createEl("h1", { text: "cMenu neo" });'),
    ("settings_h2", 'containerEl.createEl("h2", { text: "Plugin Settings" });', 'containerEl.createEl("h2", { text: "基础设置" });'),
    (
        "append_method",
        """        new obsidian.Setting(containerEl)
            .setName("cMenu append method")
            .setDesc("Choose where cMenu will append upon regeneration. To see the change, hit the refresh button below, or in the status bar menu.")
            .addDropdown((dropdown) => {
            let methods = {};
            APPEND_METHODS.map((method) => (methods[method] = method));
            dropdown.addOptions(methods);""",
        """        new obsidian.Setting(containerEl)
            .setName("挂载位置")
            .setDesc("选择底部工具栏挂载在编辑工作区还是整个窗口（修改后点击下方刷新生效）。")
            .addDropdown((dropdown) => {
            dropdown.addOptions({ workspace: "编辑工作区 (workspace)", body: "整个窗口 (body)" });""",
    ),
    (
        "aesthetic_style",
        """        new obsidian.Setting(containerEl)
            .setName("cMenu aesthetic")
            .setDesc("Choose between a glass morphism and default style for cMenu. To see the change, hit the refresh button below, or in the status bar menu.")
            .addDropdown((dropdown) => {
            let aesthetics = {};
            AESTHETIC_STYLES.map((aesthetic) => (aesthetics[aesthetic] = aesthetic));
            dropdown.addOptions(aesthetics);""",
        """        new obsidian.Setting(containerEl)
            .setName("外观样式")
            .setDesc("选择默认风格或毛玻璃透明风格（修改后点击下方刷新生效）。")
            .addDropdown((dropdown) => {
            dropdown.addOptions({ default: "默认样式 (default)", glass: "毛玻璃透明 (glass)" });""",
    ),
    (
        "columns_setting",
        """        new obsidian.Setting(containerEl)
            .setName("cMenu columns")
            .setDesc("Choose the number of columns per row to display on cMenu. To see the change, hit the refresh button below, or in the status bar menu.")""",
        """        new obsidian.Setting(containerEl)
            .setName("每行列数")
            .setDesc("设置底部工具栏每行最多显示的图标个数，超出自动换行（修改后点击下方刷新生效）。")""",
    ),
    (
        "refresh_setting",
        """        new obsidian.Setting(containerEl)
            .setName("cMenu refresh")
            .setDesc("cMenu will only refresh automatically after you have either added or deleted a command from it. To see UI changes to cMenu (above settings changes) use the refresh button. If you forget to refresh in settings, no worries. There is also a refresh button in the cMenu status bar menu.")
            .addButton((reloadButton) => {
            reloadButton
                .setIcon("cMenuReload")
                .setClass("cMenuSettingsButton")
                .setClass("cMenuSettingsButtonRefresh")
                .setTooltip("Refresh")""",
        """        new obsidian.Setting(containerEl)
            .setName("刷新工具栏")
            .setDesc("修改上方挂载位置、外观样式或列数后，点击右侧按钮立即刷新底部工具栏。")
            .addButton((reloadButton) => {
            reloadButton
                .setIcon("cMenuReload")
                .setClass("cMenuSettingsButton")
                .setClass("cMenuSettingsButtonRefresh")
                .setTooltip("立即刷新")""",
    ),
    (
        "commands_heading",
        '.setName("cMenu commands & 模板分支入口")',
        '.setName("按钮与模板分支管理")',
    ),
    (
        "delete_tooltip_settings",
        '.setTooltip("Delete")',
        '.setTooltip("删除")',
    ),
    (
        "statusbar_hideshow",
        'item.setTitle("Hide & Show");',
        'item.setTitle("显示 / 隐藏工具栏");',
    ),
    (
        "statusbar_bottom",
        'item.createDiv({ text: "Bottom", cls: "menu-item-title" });',
        'item.createDiv({ text: "距底部高度", cls: "menu-item-title" });',
    ),
    (
        "statusbar_add_tooltip",
        '.setTooltip("Add")',
        '.setTooltip("添加命令")',
    ),
    (
        "statusbar_refresh_tooltip",
        '.setTooltip("Refresh")',
        '.setTooltip("刷新")',
    ),
]

HELPER_CODE = r"""
/* ===== cMenu Local Branch Template Engine ===== */
const CMENU_LOCAL_ID = "cmenu-neo";

function formatLocalDate(d) {
    const pad = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}
function formatLocalTime(d) {
    const pad = (n) => String(n).padStart(2, "0");
    return `${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

async function insertTemplateFile(app, file) {
    const view = app.workspace.getActiveViewOfType(obsidian.MarkdownView);
    if (!view || !view.editor) {
        new obsidian.Notice("请先打开一个 Markdown 笔记再插入模板");
        return;
    }
    const editor = view.editor;
    let raw = await app.vault.read(file);
    const now = new Date();
    const noteTitle = view.file ? view.file.basename : "";
    raw = raw
        .replace(/\{\{date\}\}/g, formatLocalDate(now))
        .replace(/\{\{time\}\}/g, formatLocalTime(now))
        .replace(/\{\{title\}\}/g, noteTitle);

    const sel = editor.getSelection() || "";
    const hasCursorTag = raw.includes("{{cursor}}");
    const hasSelTag = raw.includes("{{selection}}");

    let text = raw;
    let cursorOffset = null;

    if (hasSelTag) {
        if (sel.length > 0) {
            text = text.replace(/\{\{selection\}\}/g, sel);
        } else if (!hasCursorTag) {
            cursorOffset = text.indexOf("{{selection}}");
            text = text.replace("{{selection}}", "").replace(/\{\{selection\}\}/g, "");
        } else {
            text = text.replace(/\{\{selection\}\}/g, "");
        }
    }
    if (hasCursorTag) {
        cursorOffset = text.indexOf("{{cursor}}");
        text = text.replace("{{cursor}}", "").replace(/\{\{cursor\}\}/g, "");
    }

    const from = editor.getCursor("from");
    editor.replaceSelection(text);

    if (cursorOffset !== null && cursorOffset >= 0) {
        const before = text.slice(0, cursorOffset);
        const lines = before.split("\n");
        const targetLine = from.line + lines.length - 1;
        const targetCh = lines.length === 1
            ? from.ch + lines[0].length
            : lines[lines.length - 1].length;
        editor.setCursor({ line: targetLine, ch: targetCh });
    }
    editor.focus();
}

function populateFolderMenu(app, menu, folder, maxItems) {
    const children = (folder.children || []).slice().sort((a, b) => {
        const aIsDir = a instanceof obsidian.TFolder;
        const bIsDir = b instanceof obsidian.TFolder;
        if (aIsDir !== bIsDir) return aIsDir ? -1 : 1;
        return a.name.localeCompare(b.name, "zh-Hans-CN", { numeric: true });
    });

    const validChildren = children.filter(
        (c) => (c instanceof obsidian.TFolder) || (c instanceof obsidian.TFile && c.extension === "md")
    );

    if (validChildren.length === 0) {
        menu.addItem((mi) => {
            mi.setTitle(`(空文件夹: ${folder.path || "/"})`).setDisabled(true);
        });
        return;
    }

    const limit = Number(maxItems) > 0 ? Number(maxItems) : validChildren.length;
    const directItems = validChildren.slice(0, limit);
    const overflowItems = validChildren.slice(limit);

    const addChildToMenu = (targetMenu, child) => {
        if (child instanceof obsidian.TFolder) {
            targetMenu.addItem((mi) => {
                mi.setTitle(child.name).setIcon("folder");
                if (typeof mi.setSubmenu === "function") {
                    const sub = mi.setSubmenu();
                    populateFolderMenu(app, sub, child, maxItems);
                } else {
                    mi.onClick((evt) => {
                        const subMenu = new obsidian.Menu();
                        populateFolderMenu(app, subMenu, child, maxItems);
                        subMenu.showAtMouseEvent(evt);
                    });
                }
            });
        } else if (child instanceof obsidian.TFile && child.extension === "md") {
            targetMenu.addItem((mi) => {
                mi.setTitle(child.basename)
                    .setIcon("file-text")
                    .onClick(() => {
                        insertTemplateFile(app, child);
                    });
            });
        }
    };

    directItems.forEach((child) => addChildToMenu(menu, child));

    if (overflowItems.length > 0) {
        menu.addSeparator();
        menu.addItem((mi) => {
            mi.setTitle(`更多模板 (${overflowItems.length})`).setIcon("more-horizontal");
            if (typeof mi.setSubmenu === "function") {
                const sub = mi.setSubmenu();
                overflowItems.forEach((child) => addChildToMenu(sub, child));
            }
        });
    }
}

function openTemplateBranchMenu(app, item, evt, btnEl) {
    const folderPath = (item.folderPath || "").trim().replace(/^\/+|\/+$/g, "");
    const folder = folderPath
        ? app.vault.getAbstractFileByPath(folderPath)
        : app.vault.getRoot();

    const menu = new obsidian.Menu();
    if (!folder || !(folder instanceof obsidian.TFolder)) {
        menu.addItem((mi) => {
            mi.setTitle(`未找到文件夹: ${folderPath || "/"}`).setDisabled(true);
        });
    } else {
        populateFolderMenu(app, menu, folder, item.maxItems || 0);
    }

    if (btnEl && typeof btnEl.getBoundingClientRect === "function") {
        const rect = btnEl.getBoundingClientRect();
        menu.showAtPosition({ x: rect.left, y: Math.max(8, rect.top - 6) });
    } else if (evt) {
        menu.showAtMouseEvent(evt);
    }
}

class TemplateBranchModal extends obsidian.Modal {
    constructor(app, plugin, existingItem, onSave) {
        super(app);
        this.plugin = plugin;
        this.existingItem = existingItem;
        this.onSave = onSave;
        this.name = existingItem ? existingItem.name : "模板分支";
        this.icon = existingItem ? existingItem.icon : "git-branch";
        this.folderPath = existingItem ? (existingItem.folderPath ?? "模板") : "模板";
        this.maxItems = existingItem ? Number(existingItem.maxItems || 0) : 0;
    }
    onOpen() {
        const { contentEl } = this;
        contentEl.empty();
        contentEl.createEl("h2", {
            text: this.existingItem ? "编辑模板分支入口" : "添加模板分支入口",
        });

        new obsidian.Setting(contentEl)
            .setName("入口名称")
            .setDesc("鼠标悬停在底部按钮上时显示的提示文字")
            .addText((text) =>
                text.setPlaceholder("例如：模板分支 / 括号模板")
                    .setValue(this.name)
                    .onChange((v) => (this.name = v))
            );

        new obsidian.Setting(contentEl)
            .setName("图标名称")
            .setDesc("Lucide 图标名，如 git-branch、braces、folder-tree、file-code、sparkles、layout-template")
            .addText((text) =>
                text.setPlaceholder("git-branch")
                    .setValue(this.icon)
                    .onChange((v) => (this.icon = v.trim() || "git-branch"))
            );

        new obsidian.Setting(contentEl)
            .setName("绑定模板文件夹")
            .setDesc("Obsidian 库内的相对路径（如 模板 或 模板/括号）；子文件夹会自动变为二级菜单")
            .addText((text) =>
                text.setPlaceholder("模板")
                    .setValue(this.folderPath)
                    .onChange((v) => (this.folderPath = v.trim()))
            );

        new obsidian.Setting(contentEl)
            .setName("单层最大显示数量")
            .setDesc("填 0 表示不限制；超过该数量会自动折叠到「更多模板」子菜单")
            .addText((text) =>
                text.setPlaceholder("0")
                    .setValue(String(this.maxItems))
                    .onChange((v) => {
                        const n = parseInt(v, 10);
                        this.maxItems = Number.isFinite(n) && n > 0 ? n : 0;
                    })
            );

        new obsidian.Setting(contentEl)
            .addButton((btn) =>
                btn.setButtonText("保存")
                    .setCta()
                    .onClick(() => {
                        const item = this.existingItem || {
                            id: `cmenu-branch:${Date.now()}`,
                            type: "template-branch",
                            enabled: true,
                        };
                        item.name = this.name.trim() || "模板分支";
                        item.icon = this.icon.trim() || "git-branch";
                        item.folderPath = this.folderPath.trim().replace(/^\/+|\/+$/g, "");
                        item.maxItems = this.maxItems;
                        item.type = "template-branch";
                        if (typeof item.enabled === "undefined") item.enabled = true;
                        this.onSave(item);
                        this.close();
                    })
            )
            .addButton((btn) =>
                btn.setButtonText("取消").onClick(() => this.close())
            );
    }
    onClose() {
        this.contentEl.empty();
    }
}
/* ===== End cMenu Local Branch Template Engine ===== */
"""

OLD_DEFAULT_COMMANDS = """    menuCommands: [
        {
            id: "cmenu-plugin:editor:toggle-bold",
            name: "cMenu: Toggle bold",
            icon: "bold-glyph",
        },
        {
            id: "cmenu-plugin:editor:toggle-italics",
            name: "cMenu: Toggle italics",
            icon: "italic-glyph",
        },
        {
            id: "cmenu-plugin:editor:toggle-strikethrough",
            name: "cMenu: Toggle strikethrough",
            icon: "strikethrough-glyph",
        },
        {
            id: "cmenu-plugin:underline",
            name: "cMenu: Toggle underline",
            icon: "underline-glyph",
        },
        {
            id: "cmenu-plugin:superscript",
            name: "cMenu: Toggle superscript",
            icon: "superscript-glyph",
        },
        {
            id: "cmenu-plugin:subscript",
            name: "cMenu: Toggle subscript",
            icon: "subscript-glyph",
        },
        {
            id: "cmenu-plugin:editor:toggle-code",
            name: "cMenu: Toggle code",
            icon: "code-glyph",
        },
        {
            id: "cmenu-plugin:codeblock",
            name: "cMenu: Toggle codeblock",
            icon: "codeblock-glyph",
        },
        {
            id: "cmenu-plugin:editor:toggle-blockquote",
            name: "cMenu: Toggle blockquote",
            icon: "quote-glyph",
        },
    ],"""

NEW_DEFAULT_COMMANDS = """    menuCommands: [
        {
            id: "cmenu-neo:editor:toggle-bold",
            name: "cMenu: Toggle bold",
            icon: "bold-glyph",
            enabled: true,
        },
        {
            id: "cmenu-neo:editor:toggle-italics",
            name: "cMenu: Toggle italics",
            icon: "italic-glyph",
            enabled: true,
        },
        {
            id: "cmenu-neo:editor:toggle-strikethrough",
            name: "cMenu: Toggle strikethrough",
            icon: "strikethrough-glyph",
            enabled: true,
        },
        {
            id: "cmenu-neo:underline",
            name: "cMenu: Toggle underline",
            icon: "underline-glyph",
            enabled: true,
        },
        {
            id: "cmenu-neo:superscript",
            name: "cMenu: Toggle superscript",
            icon: "superscript-glyph",
            enabled: true,
        },
        {
            id: "cmenu-neo:subscript",
            name: "cMenu: Toggle subscript",
            icon: "subscript-glyph",
            enabled: true,
        },
        {
            id: "cmenu-neo:editor:toggle-code",
            name: "cMenu: Toggle code",
            icon: "code-glyph",
            enabled: true,
        },
        {
            id: "cmenu-neo:codeblock",
            name: "cMenu: Toggle codeblock",
            icon: "codeblock-glyph",
            enabled: true,
        },
        {
            id: "cmenu-neo:editor:toggle-blockquote",
            name: "cMenu: Toggle blockquote",
            icon: "quote-glyph",
            enabled: true,
        },
        {
            id: "cmenu-branch:default-templates",
            name: "模板分支",
            icon: "git-branch",
            type: "template-branch",
            folderPath: "模板",
            maxItems: 0,
            enabled: true,
        },
    ],"""

OLD_RENDER_LOOP = """            settings.menuCommands.forEach((item) => {
                var button = new obsidian.ButtonComponent(cMenu);
                button
                    .setIcon(item.icon)
                    .setClass("cMenuCommandItem")
                    .setTooltip(item.name)
                    .onClick(() => {
                    //@ts-ignore
                    app.commands.executeCommandById(item.id);
                });
            });"""

NEW_RENDER_LOOP = """            settings.menuCommands.forEach((item) => {
                if (item.enabled === false) {
                    return;
                }
                var button = new obsidian.ButtonComponent(cMenu);
                button
                    .setIcon(item.icon || "git-branch")
                    .setClass("cMenuCommandItem")
                    .setTooltip(item.name);
                if (item.type === "template-branch") {
                    button.buttonEl.addClass("cMenuBranchItem");
                    button.onClick((evt) => {
                        openTemplateBranchMenu(app, item, evt, button.buttonEl);
                    });
                }
                else {
                    button.onClick(() => {
                        //@ts-ignore
                        app.commands.executeCommandById(item.id);
                    });
                }
            });"""

OLD_SETTINGS_COMMANDS = """        new obsidian.Setting(containerEl)
            .setName("cMenu commands")
            .setDesc("Add a command onto cMenu from Obsidian's commands library. To reorder the commands, drag and drop the command items. To delete them, use the delete buttom to the right of the command item. cMenu will not automaticaly refresh after reordering commands. Use the refresh button above.")
            .addButton((addButton) => {
            addButton
                .setIcon("cMenuAdd")
                .setTooltip("Add")
                .setClass("cMenuSettingsButton")
                .setClass("cMenuSettingsButtonAdd")
                .onClick(() => {
                new CommandPicker(this.plugin).open();
                setTimeout(() => {
                    dispatchEvent(new Event("cMenu-NewCommand"));
                }, 100);
            });
        });
        const cMenuCommandsContainer = containerEl.createEl("div", {
            cls: "cMenuSettingsTabsContainer",
        });
        Sortable.create(cMenuCommandsContainer, {
            animation: 500,
            ghostClass: "sortable-ghost",
            chosenClass: "sortable-chosen",
            dragClass: "sortable-drag",
            dragoverBubble: true,
            forceFallback: true,
            fallbackClass: "sortable-fallback",
            easing: "cubic-bezier(1, 0, 0, 1)",
            onSort: (command) => {
                const arrayResult = this.plugin.settings.menuCommands;
                const [removed] = arrayResult.splice(command.oldIndex, 1);
                arrayResult.splice(command.newIndex, 0, removed);
                this.plugin.saveSettings();
                console.log(arrayResult);
            },
        });
        this.plugin.settings.menuCommands.forEach((newCommand) => {
            const setting = new obsidian.Setting(cMenuCommandsContainer)
                .setClass("cMenuCommandItem")
                .setName(newCommand.name)
                .addButton((deleteButton) => {
                deleteButton
                    .setIcon("cMenuDelete")
                    .setTooltip("Delete")
                    .setClass("cMenuSettingsButton")
                    .setClass("cMenuSettingsButtonDelete")
                    .onClick(() => __awaiter(this, void 0, void 0, function* () {
                    this.plugin.settings.menuCommands.remove(newCommand);
                    yield this.plugin.saveSettings();
                    this.display();
                    setTimeout(() => {
                        dispatchEvent(new Event("cMenu-NewCommand"));
                    }, 100);
                    console.log(`%cCommand '${newCommand.name}' was removed from cMenu`, "color: #989cab");
                }));
            });
            setting.nameEl;
        });"""

NEW_SETTINGS_COMMANDS = """        new obsidian.Setting(containerEl)
            .setName("cMenu commands & 模板分支入口")
            .setDesc("自由拖拽排序、开关显示/隐藏，或点击右侧按钮添加普通命令 / 模板分支入口（绑定库内文件夹）。")
            .addButton((branchBtn) => {
            branchBtn
                .setButtonText("+ 模板分支")
                .setTooltip("添加一个新的模板分支入口")
                .setCta()
                .onClick(() => {
                new TemplateBranchModal(this.app, this.plugin, null, (newBranch) => __awaiter(this, void 0, void 0, function* () {
                    this.plugin.settings.menuCommands.push(newBranch);
                    yield this.plugin.saveSettings();
                    this.display();
                    setTimeout(() => {
                        dispatchEvent(new Event("cMenu-NewCommand"));
                    }, 100);
                })).open();
            });
        })
            .addButton((addButton) => {
            addButton
                .setIcon("cMenuAdd")
                .setTooltip("添加普通命令")
                .setClass("cMenuSettingsButton")
                .setClass("cMenuSettingsButtonAdd")
                .onClick(() => {
                new CommandPicker(this.plugin).open();
                setTimeout(() => {
                    dispatchEvent(new Event("cMenu-NewCommand"));
                }, 100);
            });
        });
        const cMenuCommandsContainer = containerEl.createEl("div", {
            cls: "cMenuSettingsTabsContainer",
        });
        Sortable.create(cMenuCommandsContainer, {
            animation: 500,
            ghostClass: "sortable-ghost",
            chosenClass: "sortable-chosen",
            dragClass: "sortable-drag",
            dragoverBubble: true,
            forceFallback: true,
            fallbackClass: "sortable-fallback",
            easing: "cubic-bezier(1, 0, 0, 1)",
            onSort: (command) => {
                const arrayResult = this.plugin.settings.menuCommands;
                const [removed] = arrayResult.splice(command.oldIndex, 1);
                arrayResult.splice(command.newIndex, 0, removed);
                this.plugin.saveSettings();
                setTimeout(() => {
                    dispatchEvent(new Event("cMenu-NewCommand"));
                }, 100);
            },
        });
        this.plugin.settings.menuCommands.forEach((newCommand) => {
            const isBranch = newCommand.type === "template-branch";
            const setting = new obsidian.Setting(cMenuCommandsContainer)
                .setClass("cMenuCommandItem")
                .setName(isBranch ? `[分支] ${newCommand.name}` : newCommand.name);
            if (isBranch) {
                const limitLabel = Number(newCommand.maxItems) > 0 ? `${newCommand.maxItems} 条` : "不限";
                setting.setDesc(`文件夹: ${newCommand.folderPath || "/"} | 图标: ${newCommand.icon || "git-branch"} | 单层上限: ${limitLabel}`);
            }
            setting.addToggle((toggle) => {
                toggle
                    .setTooltip("在底部工具栏中显示 / 隐藏")
                    .setValue(newCommand.enabled !== false)
                    .onChange((val) => __awaiter(this, void 0, void 0, function* () {
                    newCommand.enabled = val;
                    yield this.plugin.saveSettings();
                    setTimeout(() => {
                        dispatchEvent(new Event("cMenu-NewCommand"));
                    }, 50);
                }));
            });
            if (isBranch) {
                setting.addButton((editButton) => {
                    editButton
                        .setIcon("pencil")
                        .setTooltip("编辑分支入口")
                        .onClick(() => {
                        new TemplateBranchModal(this.app, this.plugin, newCommand, () => __awaiter(this, void 0, void 0, function* () {
                            yield this.plugin.saveSettings();
                            this.display();
                            setTimeout(() => {
                                dispatchEvent(new Event("cMenu-NewCommand"));
                            }, 100);
                        })).open();
                    });
                });
            }
            setting.addButton((deleteButton) => {
                deleteButton
                    .setIcon("cMenuDelete")
                    .setTooltip("Delete")
                    .setClass("cMenuSettingsButton")
                    .setClass("cMenuSettingsButtonDelete")
                    .onClick(() => __awaiter(this, void 0, void 0, function* () {
                    this.plugin.settings.menuCommands.remove(newCommand);
                    yield this.plugin.saveSettings();
                    this.display();
                    setTimeout(() => {
                        dispatchEvent(new Event("cMenu-NewCommand"));
                    }, 100);
                    console.log(`%cCommand '${newCommand.name}' was removed from cMenu`, "color: #989cab");
                }));
            });
            setting.nameEl;
        });"""

OLD_LOAD_SETTINGS = """    loadSettings() {
        return __awaiter(this, void 0, void 0, function* () {
            this.settings = Object.assign({}, DEFAULT_SETTINGS, yield this.loadData());
        });
    }"""

NEW_LOAD_SETTINGS = """    loadSettings() {
        return __awaiter(this, void 0, void 0, function* () {
            const loaded = yield this.loadData();
            this.settings = Object.assign({}, DEFAULT_SETTINGS, loaded);
            let migrated = false;
            if (Array.isArray(this.settings.menuCommands)) {
                this.settings.menuCommands.forEach((cmd) => {
                    if (cmd && typeof cmd.id === "string" && (cmd.id.startsWith("cmenu-plugin:") || cmd.id.startsWith("cmenu-plugin-local:"))) {
                        cmd.id = cmd.id.replace(/^cmenu-plugin(?:-local)?:/, `${CMENU_LOCAL_ID}:`);
                        migrated = true;
                    }
                    if (cmd && Array.isArray(cmd.subCommands)) {
                        cmd.subCommands.forEach((sub) => {
                            if (sub && typeof sub.id === "string" && (sub.id.startsWith("cmenu-plugin:") || sub.id.startsWith("cmenu-plugin-local:"))) {
                                sub.id = sub.id.replace(/^cmenu-plugin(?:-local)?:/, `${CMENU_LOCAL_ID}:`);
                                migrated = true;
                            }
                        });
                    }
                });
                const hasBranch = this.settings.menuCommands.some((c) => c && c.type === "template-branch");
                if (!hasBranch && !this.settings._branchInitialized) {
                    this.settings.menuCommands.push({
                        id: "cmenu-branch:default-templates",
                        name: "模板分支",
                        icon: "git-branch",
                        type: "template-branch",
                        folderPath: "模板",
                        maxItems: 0,
                        enabled: true,
                    });
                    this.settings._branchInitialized = true;
                    migrated = true;
                }
            }
            if (migrated) {
                yield this.saveSettings();
            }
        });
    }"""


def normalize_eol(s: str, eol: str) -> str:
    return s.replace("\r\n", "\n").replace("\n", eol)


def patch_main_js(main_js_path: pathlib.Path) -> str:
    raw = main_js_path.read_text(encoding="utf-8")
    if PATCH_MARKER in raw:
        return "already_patched"

    eol = "\r\n" if "\r\n" in raw else "\n"
    content = raw.replace("\r\n", "\n")

    # 1. Insert helper engine right before DEFAULT_SETTINGS
    anchor_helper = "const APPEND_METHODS = [\"body\", \"workspace\"];"
    if content.count(anchor_helper) != 1:
        raise RuntimeError(f"Anchor APPEND_METHODS count={content.count(anchor_helper)}")
    content = content.replace(anchor_helper, HELPER_CODE + "\n" + anchor_helper, 1)

    replacements = [
        ("default_commands", OLD_DEFAULT_COMMANDS, NEW_DEFAULT_COMMANDS),
        ("render_loop", OLD_RENDER_LOOP, NEW_RENDER_LOOP),
        ("settings_commands", OLD_SETTINGS_COMMANDS, NEW_SETTINGS_COMMANDS),
        ("load_settings", OLD_LOAD_SETTINGS, NEW_LOAD_SETTINGS),
    ]
    for name, target, repl in replacements:
        cnt = content.count(target)
        if cnt != 1:
            raise RuntimeError(f"Anchor '{name}' expected 1 match, found {cnt}")
        content = content.replace(target, repl, 1)

    content = content + f"\n{PATCH_MARKER}\n"
    out_text = normalize_eol(content, eol)
    with main_js_path.open("w", encoding="utf-8", newline="") as f:
        f.write(out_text)
    return "patched"


def patch_manifest(manifest_path: pathlib.Path) -> str:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    target_version = "1.2.0"
    target_author = "SkyWander506 (based on cMenu by Chetachi)"
    target_author_url = "https://github.com/SkyWander506"
    target_desc = "cMenu neo：深度汉化与增强改造版，支持自由合并命令分组（悬停展开/点击钉住双态子栏）、双栏单窗格居中跟随、状态栏实时调高浮窗、文件夹驱动模板分支，内置 5 种多级横向分支与对比（零外部CSS依赖）、波浪线与高亮颜色自定义。"
    if (
        data.get("id") == "cmenu-neo"
        and data.get("name") == "cMenu neo"
        and data.get("version") == target_version
        and data.get("author") == target_author
        and data.get("authorUrl") == target_author_url
        and data.get("description") == target_desc
    ):
        return "already_isolated"
    data["id"] = "cmenu-neo"
    data["name"] = "cMenu neo"
    data["version"] = target_version
    data["description"] = target_desc
    data["author"] = target_author
    data["authorUrl"] = target_author_url
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    with manifest_path.open("w", encoding="utf-8", newline="") as f:
        f.write(text)
    return "isolated"


def migrate_data_json(data_path: pathlib.Path) -> str:
    if not data_path.exists():
        return "no_data_json"
    data = json.loads(data_path.read_text(encoding="utf-8"))
    changed = False
    cmds = data.get("menuCommands")
    if isinstance(cmds, list):
        for cmd in cmds:
            if isinstance(cmd, dict) and isinstance(cmd.get("id"), str):
                for old_prefix in ("cmenu-plugin:", "cmenu-plugin-local:"):
                    if cmd["id"].startswith(old_prefix):
                        cmd["id"] = "cmenu-neo:" + cmd["id"][len(old_prefix):]
                        changed = True
                        break
            if isinstance(cmd, dict) and isinstance(cmd.get("subCommands"), list):
                for sub in cmd["subCommands"]:
                    if isinstance(sub, dict) and isinstance(sub.get("id"), str):
                        for old_prefix in ("cmenu-plugin:", "cmenu-plugin-local:"):
                            if sub["id"].startswith(old_prefix):
                                sub["id"] = "cmenu-neo:" + sub["id"][len(old_prefix):]
                                changed = True
                                break
        if not any(isinstance(c, dict) and c.get("type") == "template-branch" for c in cmds) and not data.get("_branchInitialized"):
            cmds.append({
                "id": "cmenu-branch:default-templates",
                "name": "模板分支",
                "icon": "git-branch",
                "type": "template-branch",
                "folderPath": "模板",
                "maxItems": 0,
                "enabled": True,
            })
            data["_branchInitialized"] = True
            changed = True
    if not changed:
        return "unchanged"
    with data_path.open("w", encoding="utf-8", newline="") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return "migrated"


def patch_i18n_zh(main_js_path: pathlib.Path, data_path: pathlib.Path) -> tuple[str, str]:
    raw = main_js_path.read_text(encoding="utf-8")
    js_status = "already_zh"
    if ZH_PATCH_MARKER not in raw:
        eol = "\r\n" if "\r\n" in raw else "\n"
        content = raw.replace("\r\n", "\n")
        for name, target, repl in ZH_REPLACEMENTS:
            cnt = content.count(target)
            if cnt == 0:
                raise RuntimeError(f"ZH anchor '{name}' not found")
            content = content.replace(target, repl)
        content = content + f"\n{ZH_PATCH_MARKER}\n"
        with main_js_path.open("w", encoding="utf-8", newline="") as f:
            f.write(normalize_eol(content, eol))
        js_status = "zh_patched"

    data_status = "unchanged"
    if data_path.exists():
        data = json.loads(data_path.read_text(encoding="utf-8"))
        changed = False
        for cmd in data.get("menuCommands", []):
            if isinstance(cmd, dict) and cmd.get("name") in ZH_DEFAULT_NAMES:
                cmd["name"] = ZH_DEFAULT_NAMES[cmd["name"]]
                changed = True
        if changed:
            with data_path.open("w", encoding="utf-8", newline="") as f:
                f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
            data_status = "zh_names_updated"
    return js_status, data_status


OLD_MOUNT_BLOCK = """const setBottomValue = (cMenuBottomValue, cMenuNumRows) => {
    let cMenuModalBar = document.getElementById("cMenuModalBar");
    if (cMenuModalBar) {
        cMenuModalBar.setAttribute("style", `left: calc(50% - calc(${cMenuModalBar.offsetWidth}px / 2)); bottom: ${cMenuBottomValue}em; grid-template-columns: ${"1fr ".repeat(cMenuNumRows)}`);
    }
};

function selfDestruct() {
    let cMenuModalBar = document.getElementById("cMenuModalBar");
    if (cMenuModalBar) {
        if (cMenuModalBar.firstChild) {
            cMenuModalBar.removeChild(cMenuModalBar.firstChild);
        }
        cMenuModalBar.remove();
    }
}
function cMenuPopover(app, settings) {
    function createMenu() {
        const generateMenu = () => {
            var cMenu = createEl("div");
            if (cMenu) {
                cMenu.setAttribute("style", `left: calc(50% - calc(${cMenu.offsetWidth}px / 2)); bottom: ${settings.cMenuBottomValue}em; grid-template-columns: ${"1fr ".repeat(settings.cMenuNumRows)}`);
            }
            cMenu.setAttribute("id", "cMenuModalBar");
            settings.aestheticStyle == "default"
                ? cMenu.addClass("cMenuDefaultAesthetic")
                : cMenu.addClass("cMenuGlassAesthetic");
            settings.appendMethod == "workspace"
                ? document.body
                    .querySelector(".mod-vertical.mod-root")
                    .insertAdjacentElement("afterbegin", cMenu)
                : document.body.appendChild(cMenu);"""

NEW_MOUNT_BLOCK = """const setBottomValue = (cMenuBottomValue, cMenuNumRows) => {
    let cMenuModalBar = document.getElementById("cMenuModalBar");
    if (cMenuModalBar) {
        cMenuModalBar.setAttribute("style", `left: 50%; transform: translateX(-50%); bottom: ${cMenuBottomValue}em; grid-template-columns: ${"1fr ".repeat(cMenuNumRows)}`);
    }
};

function getMountTarget(settings, markdownView) {
    if (settings.appendMethod === "workspace" && markdownView && markdownView.containerEl) {
        return markdownView.containerEl;
    }
    if (settings.appendMethod === "root") {
        return document.body.querySelector(".mod-vertical.mod-root") || document.body;
    }
    return document.body;
}

function selfDestruct() {
    let cMenuModalBar = document.getElementById("cMenuModalBar");
    if (cMenuModalBar) {
        if (cMenuModalBar.firstChild) {
            cMenuModalBar.removeChild(cMenuModalBar.firstChild);
        }
        cMenuModalBar.remove();
    }
}
function cMenuPopover(app, settings) {
    function createMenu() {
        let Markdown = app.workspace.getActiveViewOfType(obsidian.MarkdownView);
        const generateMenu = () => {
            var cMenu = createEl("div");
            if (cMenu) {
                cMenu.setAttribute("style", `left: 50%; transform: translateX(-50%); bottom: ${settings.cMenuBottomValue}em; grid-template-columns: ${"1fr ".repeat(settings.cMenuNumRows)}`);
            }
            cMenu.setAttribute("id", "cMenuModalBar");
            settings.aestheticStyle == "default"
                ? cMenu.addClass("cMenuDefaultAesthetic")
                : cMenu.addClass("cMenuGlassAesthetic");
            const mountTarget = getMountTarget(settings, Markdown);
            if (mountTarget === Markdown?.containerEl) {
                if (getComputedStyle(mountTarget).position === "static") {
                    mountTarget.style.position = "relative";
                }
                mountTarget.appendChild(cMenu);
            }
            else if (settings.appendMethod === "root") {
                mountTarget.insertAdjacentElement("afterbegin", cMenu);
            }
            else {
                mountTarget.appendChild(cMenu);
            }"""

OLD_POPOVER_TAIL = """        let Markdown = app.workspace.getActiveViewOfType(obsidian.MarkdownView);
        if (Markdown) {
            var cMenuModalBar = document.getElementById("cMenuModalBar");
            if (cMenuModalBar) {
                return;
            }"""

NEW_POPOVER_TAIL = """        if (Markdown) {
            var cMenuModalBar = document.getElementById("cMenuModalBar");
            if (cMenuModalBar) {
                const mountTarget = getMountTarget(settings, Markdown);
                if (mountTarget && cMenuModalBar.parentElement !== mountTarget) {
                    if (mountTarget === Markdown.containerEl && getComputedStyle(mountTarget).position === "static") {
                        mountTarget.style.position = "relative";
                    }
                    mountTarget.appendChild(cMenuModalBar);
                    setBottomValue(settings.cMenuBottomValue, settings.cMenuNumRows);
                }
                return;
            }"""


def patch_mount_fix(main_js_path: pathlib.Path) -> str:
    raw = main_js_path.read_text(encoding="utf-8")
    if MOUNT_FIX_MARKER in raw:
        return "already_fixed"
    eol = "\r\n" if "\r\n" in raw else "\n"
    content = raw.replace("\r\n", "\n")

    for name, target, repl in [
        ("mount_block", OLD_MOUNT_BLOCK, NEW_MOUNT_BLOCK),
        ("popover_tail", OLD_POPOVER_TAIL, NEW_POPOVER_TAIL),
        (
            "mount_dropdown",
            'dropdown.addOptions({ workspace: "编辑工作区 (workspace)", body: "整个窗口 (body)" });',
            'dropdown.addOptions({ workspace: "当前编辑窗口（跟随分屏，推荐）", root: "整个中间工作区（跨分屏居中）", body: "整个软件窗口 (body)" });',
        ),
    ]:
        cnt = content.count(target)
        if cnt != 1:
            raise RuntimeError(f"Mount fix anchor '{name}' expected 1 match, found {cnt}")
        content = content.replace(target, repl, 1)

    content = content + f"\n{MOUNT_FIX_MARKER}\n"
    with main_js_path.open("w", encoding="utf-8", newline="") as f:
        f.write(normalize_eol(content, eol))
    return "mount_fixed"


def main() -> int:
    parser = argparse.ArgumentParser(description="Patch cMenu v1.1.2 into cMenu (Local)")
    parser.add_argument("--plugin-dir", required=True, type=pathlib.Path)
    parser.add_argument("--isolate", action="store_true")
    parser.add_argument("--zh", action="store_true", help="Apply Chinese UI localization")
    args = parser.parse_args()

    main_js = args.plugin_dir / "main.js"
    manifest = args.plugin_dir / "manifest.json"
    data_json = args.plugin_dir / "data.json"

    if not main_js.exists() or not manifest.exists():
        print(f"ERROR: Missing main.js or manifest.json in {args.plugin_dir}", file=sys.stderr)
        return 1

    print("main.js:", patch_main_js(main_js))
    if args.isolate:
        print("manifest.json:", patch_manifest(manifest))
        print("data.json:", migrate_data_json(data_json))
    if args.zh:
        js_s, data_s = patch_i18n_zh(main_js, data_json)
        print("i18n main.js:", js_s)
        print("i18n data.json:", data_s)
    print("mount fix:", patch_mount_fix(main_js))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
