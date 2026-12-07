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

async function insertTemplateText(app, rawText) {
    const view = app.workspace.getActiveViewOfType(obsidian.MarkdownView);
    if (!view || !view.editor) {
        new obsidian.Notice("请先打开一个 Markdown 笔记再插入");
        return;
    }
    const editor = view.editor;
    let raw = String(rawText ?? "");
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

async function insertTemplateFile(app, file) {
    const raw = await app.vault.read(file);
    await insertTemplateText(app, raw);
}

async function executeSnippetSource(app, entry) {
    if (!entry) return;
    if (entry.sourceType === "file") {
        const fp = (entry.filePath || "").trim().replace(/^\/+|\/+$/g, "");
        if (!fp) {
            new obsidian.Notice("未指定模板文件路径");
            return;
        }
        let target = app.vault.getAbstractFileByPath(fp);
        if (!target && !fp.endsWith(".md")) {
            target = app.vault.getAbstractFileByPath(fp + ".md");
        }
        if (!target || !(target instanceof obsidian.TFile)) {
            new obsidian.Notice(`未找到模板文件: ${fp}`);
            return;
        }
        await insertTemplateFile(app, target);
        return;
    }
    await insertTemplateText(app, entry.content ?? "");
}

function applyButtonDisplay(el, iconOrGlyph, fallbackIcon) {
    if (!el) return;
    el.empty();
    const raw = (iconOrGlyph || "").trim();
    if (!raw) {
        obsidian.setIcon(el, fallbackIcon || "git-branch");
        return;
    }
    if (raw.length >= 2 && /^[a-zA-Z0-9_-]+$/.test(raw)) {
        obsidian.setIcon(el, raw);
        if (el.querySelector("svg")) {
            return;
        }
        el.empty();
    }
    const span = el.createSpan({ cls: "cMenuGlyphText", text: raw });
    if (raw.length >= 3) {
        span.addClass("is-compact");
    }
}

function getBranchMode(item) {
    if (!item) return "folder";
    if (item.branchMode === "single" || item.branchMode === "group" || item.branchMode === "folder") {
        return item.branchMode;
    }
    return "folder";
}

function normalizeVaultPath(p) {
    return String(p || "")
        .replace(/\\/g, "/")
        .replace(/\/+/g, "/")
        .trim()
        .replace(/^\/+|\/+$/g, "");
}

function getTemplateRootFolder(plugin) {
    const raw = plugin && plugin.settings && typeof plugin.settings.templateRootFolder === "string"
        ? plugin.settings.templateRootFolder
        : "模板";
    return normalizeVaultPath(raw);
}

function listAllVaultFolders(app) {
    const folders = [];
    const all = app.vault.getAllLoadedFiles ? app.vault.getAllLoadedFiles() : [];
    all.forEach((f) => {
        if (f instanceof obsidian.TFolder) {
            const p = normalizeVaultPath(f.path);
            if (!folders.includes(p)) {
                folders.push(p);
            }
        }
    });
    folders.sort((a, b) => {
        if (a === "" && b !== "") return -1;
        if (b === "" && a !== "") return 1;
        return a.localeCompare(b, "zh-Hans-CN", { numeric: true });
    });
    return folders;
}

async function ensureVaultFolder(app, folderPath) {
    const clean = normalizeVaultPath(folderPath);
    if (!clean) return app.vault.getRoot();
    const parts = clean.split("/");
    let cur = "";
    for (const part of parts) {
        cur = cur ? `${cur}/${part}` : part;
        const existing = app.vault.getAbstractFileByPath(cur);
        if (!existing) {
            await app.vault.createFolder(cur);
        }
    }
    return app.vault.getAbstractFileByPath(clean);
}

function scanTemplatesInRoot(app, rootPath) {
    const cleanRoot = normalizeVaultPath(rootPath);
    const rootObj = cleanRoot
        ? app.vault.getAbstractFileByPath(cleanRoot)
        : app.vault.getRoot();
    const files = [];
    const folders = [];
    const exists = !!(rootObj && rootObj instanceof obsidian.TFolder);
    if (!exists) {
        return { exists: false, files, folders };
    }
    const walk = (folder, relPrefix) => {
        const children = (folder.children || []).slice().sort((a, b) => {
            const aDir = a instanceof obsidian.TFolder;
            const bDir = b instanceof obsidian.TFolder;
            if (aDir !== bDir) return aDir ? -1 : 1;
            return a.name.localeCompare(b.name, "zh-Hans-CN", { numeric: true });
        });
        children.forEach((child) => {
            if (child instanceof obsidian.TFolder) {
                const rel = relPrefix ? `${relPrefix}/${child.name}` : child.name;
                folders.push({
                    path: normalizeVaultPath(child.path),
                    relPath: rel,
                    name: child.name,
                });
                walk(child, rel);
            } else if (child instanceof obsidian.TFile && child.extension === "md") {
                const rel = relPrefix ? `${relPrefix}/${child.name}` : child.name;
                files.push({
                    path: normalizeVaultPath(child.path),
                    relPath: rel,
                    basename: child.basename,
                    file: child,
                });
            }
        });
    };
    walk(rootObj, "");
    return { exists: true, files, folders };
}

async function openMarkdownFileInEditor(app, fileOrPath, closeSettings) {
    let target = fileOrPath;
    if (typeof fileOrPath === "string") {
        const clean = normalizeVaultPath(fileOrPath);
        target = app.vault.getAbstractFileByPath(clean) || (!clean.endsWith(".md") ? app.vault.getAbstractFileByPath(clean + ".md") : null);
    }
    if (!target || !(target instanceof obsidian.TFile)) {
        new obsidian.Notice("未找到目标模板文件，请确认文件是否存在");
        return;
    }
    if (closeSettings && app.setting && typeof app.setting.close === "function") {
        try {
            app.setting.close();
        } catch (e) {}
    }
    try {
        const leaf = typeof app.workspace.getLeaf === "function"
            ? app.workspace.getLeaf("tab")
            : app.workspace.getUnpinnedLeaf();
        if (leaf && typeof leaf.openFile === "function") {
            await leaf.openFile(target, { active: true });
        }
    } catch (e) {
        new obsidian.Notice("打开模板文件失败：" + (e && e.message ? e.message : String(e)));
    }
}

async function createNewTemplateFile(app, rootPath, rawName, initialBody) {
    const cleanRoot = normalizeVaultPath(rootPath);
    let cleanName = normalizeVaultPath(rawName);
    if (!cleanName) {
        throw new Error("请输入新模板文档名称");
    }
    if (!cleanName.toLowerCase().endsWith(".md")) {
        cleanName += ".md";
    }
    const fullPath = cleanRoot ? `${cleanRoot}/${cleanName}` : cleanName;
    const existing = app.vault.getAbstractFileByPath(fullPath);
    if (existing && existing instanceof obsidian.TFile) {
        new obsidian.Notice(`模板文件已存在，已直接绑定：${fullPath}`);
        return { file: existing, created: false, hasCustomBody: false };
    }
    const lastSlash = fullPath.lastIndexOf("/");
    if (lastSlash > 0) {
        await ensureVaultFolder(app, fullPath.slice(0, lastSlash));
    }
    const hasCustomBody = typeof initialBody === "string" && initialBody.trim().length > 0;
    const bodyToWrite = hasCustomBody
        ? initialBody
        : "<!-- cMenu neo 模板：支持 {{selection}}（选中文字）、{{cursor}}（光标落点）、{{date}}、{{time}}、{{title}} -->\n{{selection}}{{cursor}}";
    const createdFile = await app.vault.create(fullPath, bodyToWrite);
    new obsidian.Notice(hasCustomBody ? `已保存模板文档：${fullPath}` : `已新建模板：${fullPath}`);
    return { file: createdFile, created: true, hasCustomBody };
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

    // If the bound folder contains exactly 1 .md file and no subfolders, insert it directly without popping a 1-item menu
    if (folder && folder instanceof obsidian.TFolder) {
        const validChildren = (folder.children || []).filter(
            (c) => (c instanceof obsidian.TFolder) || (c instanceof obsidian.TFile && c.extension === "md")
        );
        if (validChildren.length === 1 && validChildren[0] instanceof obsidian.TFile) {
            insertTemplateFile(app, validChildren[0]);
            return;
        }
    }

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

function populateTemplateSelectOptions(selectEl, scan, rootPath, currentSelection, includeFolderMenus) {
    selectEl.empty();
    const allValues = new Set();
    const addOpt = (parent, value, label) => {
        parent.createEl("option", { value, text: label });
        allValues.add(value);
    };

    const fileGroup = selectEl.createEl("optgroup", {
        attr: { label: "已有 .md 模板文档（点击按钮直插全文）" },
    });
    if (scan.files.length === 0) {
        const emptyOpt = fileGroup.createEl("option", {
            value: "__empty__",
            text: "（当前模板文件夹暂无 .md 文档）",
        });
        emptyOpt.disabled = true;
    } else {
        scan.files.forEach((f) => {
            addOpt(fileGroup, `file:${f.path}`, `📄 ${f.relPath}`);
        });
    }

    const createGroup = selectEl.createEl("optgroup", { attr: { label: "新建文档" } });
    addOpt(createGroup, "__create__", "➕ 新建模板文档...（保存后自动打开）");

    if (includeFolderMenus) {
        const folderGroup = selectEl.createEl("optgroup", {
            attr: { label: "📂 文件夹菜单（点击按钮弹出多级菜单）" },
        });
        addOpt(
            folderGroup,
            `folder:${rootPath}`,
            `📂 [文件夹菜单] ${rootPath || "/"}（全部）`
        );
        scan.folders.forEach((d) => {
            addOpt(folderGroup, `folder:${d.path}`, `📂 [文件夹菜单] ${d.relPath}/`);
        });
    }

    if (currentSelection && !allValues.has(currentSelection)) {
        const legacyGroup = selectEl.createEl("optgroup", {
            attr: { label: "当前已绑定（模板文件夹外）" },
        });
        if (currentSelection.startsWith("file:")) {
            const p = currentSelection.slice(5);
            addOpt(legacyGroup, currentSelection, `📄 ${p || "(未指定)"}`);
        } else if (currentSelection.startsWith("folder:")) {
            const p = currentSelection.slice(7);
            addOpt(legacyGroup, currentSelection, `📂 [文件夹菜单] ${p || "/"}`);
        }
    }

    if (currentSelection) {
        selectEl.value = currentSelection;
    }
}

function getFolderDirectSummary(app, folderPath) {
    const clean = normalizeVaultPath(folderPath);
    const folder = clean ? app.vault.getAbstractFileByPath(clean) : app.vault.getRoot();
    if (!folder || !(folder instanceof obsidian.TFolder)) {
        return { exists: false, files: [], subfolders: [], total: 0 };
    }
    const children = (folder.children || []).slice().sort((a, b) =>
        a.name.localeCompare(b.name, "zh-Hans-CN", { numeric: true })
    );
    const files = children.filter((c) => c instanceof obsidian.TFile && c.extension === "md");
    const subfolders = children.filter((c) => c instanceof obsidian.TFolder);
    return { exists: true, files, subfolders, total: files.length + subfolders.length };
}

function populateFolderOnlySelectOptions(app, selectEl, scan, rootPath, currentFolder) {
    selectEl.empty();
    const allValues = new Set();
    const addOpt = (parent, value, label) => {
        parent.createEl("option", { value, text: label });
        allValues.add(value);
    };

    const folderGroup = selectEl.createEl("optgroup", {
        attr: { label: "选择模板文件夹（悬停展开统一横向子按钮）" },
    });
    const rootInfo = getFolderDirectSummary(app, rootPath);
    const rootMeta = `${rootInfo.files.length} 个 .md${rootInfo.subfolders.length ? ` + ${rootInfo.subfolders.length} 个子目录` : ""}`;
    addOpt(folderGroup, rootPath, `📂 ${rootPath || "/"}（${rootMeta}）`);

    scan.folders.forEach((d) => {
        const info = getFolderDirectSummary(app, d.path);
        const meta = `${info.files.length} 个 .md${info.subfolders.length ? ` + ${info.subfolders.length} 个子目录` : ""}`;
        addOpt(folderGroup, d.path, `📂 ${d.relPath}/（${meta}）`);
    });

    const cleanCur = normalizeVaultPath(currentFolder);
    if (cleanCur && !allValues.has(cleanCur)) {
        const legacyGroup = selectEl.createEl("optgroup", {
            attr: { label: "当前已绑定（模板文件夹外）" },
        });
        const info = getFolderDirectSummary(app, cleanCur);
        addOpt(legacyGroup, cleanCur, `📂 ${cleanCur}/（${info.files.length} 个 .md）`);
    }

    selectEl.value = allValues.has(cleanCur) ? cleanCur : rootPath;
}

class GroupCommandPicker extends obsidian.FuzzySuggestModal {
    constructor(plugin, onPick, placeholderText) {
        super(plugin.app);
        this.plugin = plugin;
        this.onPick = onPick;
        this.setPlaceholder(placeholderText || "搜索并选择一个 Obsidian 命令...");
    }
    getItems() {
        //@ts-ignore
        return this.app.commands.listCommands();
    }
    getItemText(item) {
        return item.name;
    }
    onChooseItem(item) {
        const picked = {
            id: item.id,
            name: item.name,
            icon: item.icon || "command",
        };
        this.onPick(picked);
    }
}

class UnifiedButtonModal extends obsidian.Modal {
    constructor(app, plugin, existingItem, onSave) {
        super(app);
        this.plugin = plugin;
        this.existingItem = existingItem;
        this.onSave = onSave;

        const rootPath = getTemplateRootFolder(plugin);
        const isBranch = !!(existingItem && existingItem.type === "template-branch");
        const isCmdGroup = !!(existingItem && existingItem.type === "command-group");
        const isPlainCmd = !!(existingItem && !isBranch && !isCmdGroup);

        const origMode = isBranch ? getBranchMode(existingItem) : "single";
        const origSourceType = isBranch ? (existingItem.sourceType || "inline") : "inline";
        const origSubs = isBranch && Array.isArray(existingItem.subItems) ? existingItem.subItems : [];
        const allSubsAreFiles = origSubs.length > 0 && origSubs.every((s) => s.sourceType === "file");

        // 2x3 top axes:
        // 1) uiTab: "single" (单按钮) | "merge" (按钮合并)
        // 2) contentType: "command" (命令) | "symbol" (符号) | "template" (模板 .md)
        if (!existingItem) {
            this.uiTab = "single";
            this.contentType = "command";
        } else if (isCmdGroup) {
            this.uiTab = "merge";
            this.contentType = "command";
        } else if (isPlainCmd) {
            this.uiTab = "single";
            this.contentType = "command";
        } else {
            this.uiTab = (origMode === "group" || origMode === "folder") ? "merge" : "single";
            if (this.uiTab === "single") {
                this.contentType = (origSourceType === "file") ? "template" : "symbol";
            } else {
                this.contentType = (origMode === "folder" || allSubsAreFiles) ? "template" : "symbol";
            }
        }

        this.name = existingItem ? (existingItem.name || "") : "";
        this.icon = existingItem ? (existingItem.icon || "") : "";
        this.content = isBranch ? (existingItem.content ?? "") : "";
        this.lastAutoName = this.name;
        this.lastAutoIcon = this.icon;

        // Single-command state
        this.commandId = isPlainCmd ? (existingItem.id || "") : "";
        this.commandOrigName = isPlainCmd ? (existingItem.name || existingItem.id || "") : "";

        // Merge-command state
        this.subCommands = isCmdGroup && Array.isArray(existingItem.subCommands)
            ? existingItem.subCommands.map((s) => Object.assign({}, s))
            : [];
        this.pulledFromMainIds = [];
        this.ejectedToMain = [];

        // Single-template state (only .md files or __create__, never folders)
        this.templateSelection = (isBranch && origMode === "single" && origSourceType === "file" && existingItem.filePath)
            ? `file:${normalizeVaultPath(existingItem.filePath)}`
            : "";
        this.newDocName = "";
        this.newDocBody = "";

        // Merge-symbol state: direct multi-input rows (>= 2)
        const inlineRows = origSubs
            .filter((s) => (s.sourceType || "inline") !== "file")
            .map((s) => ({
                id: s.id || `sub-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
                name: s.name || "",
                icon: s.icon || "",
                content: s.content ?? "",
            }));
        while (inlineRows.length < 2) {
            inlineRows.push({
                id: `sub-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
                name: "",
                icon: "",
                content: "",
            });
        }
        this.mergeSymRows = inlineRows;

        // Merge-template state: "folder" (选文件夹) | "manual" (手动选多个文档)
        this.mergeTplSource = (isBranch && origMode === "group" && allSubsAreFiles) ? "manual" : "folder";
        this.folderPath = (isBranch && origMode === "folder")
            ? normalizeVaultPath(existingItem.folderPath ?? rootPath)
            : rootPath;
        this.maxItems = isBranch ? Number(existingItem.maxItems || 0) : 0;

        const fileRows = origSubs
            .filter((s) => s.sourceType === "file")
            .map((s) => ({
                id: s.id || `sub-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
                name: s.name || "",
                icon: s.icon || "",
                templateSelection: s.filePath ? `file:${normalizeVaultPath(s.filePath)}` : "",
                newDocName: "",
                newDocBody: "",
            }));
        while (fileRows.length < 2) {
            fileRows.push({
                id: `sub-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
                name: "",
                icon: "",
                templateSelection: "",
                newDocName: "",
                newDocBody: "",
            });
        }
        this.mergeTplRows = fileRows;
    }

    applyAutoName(candidate) {
        const clean = (candidate || "").trim();
        if (!clean) return;
        if (!this.name.trim() || this.name.trim() === this.lastAutoName) {
            this.name = clean;
            this.lastAutoName = clean;
        }
    }

    applyAutoIcon(candidate) {
        const clean = (candidate || "").trim();
        if (!clean) return;
        if (!this.icon.trim() || this.icon.trim() === this.lastAutoIcon) {
            this.icon = clean;
            this.lastAutoIcon = clean;
        }
    }

    onOpen() {
        this.render();
    }

    render() {
        const { contentEl } = this;
        contentEl.empty();
        contentEl.addClass("cMenuTemplateModal");
        contentEl.createEl("h2", {
            text: this.existingItem ? "编辑按钮" : "添加按钮",
        });

        const rootPath = getTemplateRootFolder(this.plugin);
        const scan = scanTemplatesInRoot(this.app, rootPath);

        // Row 1: 按钮形态（单按钮 | 按钮合并）
        const modeSetting = new obsidian.Setting(contentEl)
            .setName("按钮形态")
            .setDesc("单按钮点击直接执行；按钮合并带右上角 ◥ 角标，悬停横向展开多个子按钮、点击可钉住常驻");
        const segWrap = modeSetting.controlEl.createDiv({ cls: "cMenuModeSeg" });
        [
            { key: "single", label: "单按钮" },
            { key: "merge", label: "按钮合并" },
        ].forEach((m) => {
            const b = segWrap.createEl("button", {
                text: m.label,
                cls: "cMenuModeSegBtn" + (this.uiTab === m.key ? " is-active" : ""),
            });
            b.addEventListener("click", () => {
                if (this.uiTab === m.key) return;
                // Seamless carry-over when switching single <-> merge
                if (this.uiTab === "single" && m.key === "merge") {
                    if (this.contentType === "command" && this.commandId) {
                        if (!this.subCommands.some((s) => s.id === this.commandId)) {
                            this.subCommands.unshift({
                                id: this.commandId,
                                name: this.name.trim() || this.commandOrigName || this.commandId,
                                icon: this.icon.trim() || "command",
                            });
                        }
                    } else if (this.contentType === "symbol" && this.content.trim()) {
                        if (!this.mergeSymRows[0].content.trim()) {
                            this.mergeSymRows[0].content = this.content;
                            this.mergeSymRows[0].icon = this.icon.trim() || this.content.trim().slice(0, 2);
                            this.mergeSymRows[0].name = this.name.trim();
                        }
                    } else if (this.contentType === "template" && this.templateSelection.startsWith("file:")) {
                        if (!this.mergeTplRows[0].templateSelection) {
                            this.mergeTplRows[0].templateSelection = this.templateSelection;
                            this.mergeTplRows[0].name = this.name.trim();
                            this.mergeTplRows[0].icon = this.icon.trim();
                        }
                    }
                } else if (this.uiTab === "merge" && m.key === "single") {
                    if (this.contentType === "command" && !this.commandId && this.subCommands.length > 0) {
                        const first = this.subCommands[0];
                        this.commandId = first.id || "";
                        this.commandOrigName = first.name || first.id || "";
                        this.applyAutoName(first.name || "");
                        this.applyAutoIcon(first.icon || "command");
                    }
                }
                this.uiTab = m.key;
                this.render();
            });
        });

        // Row 2: 内容类型（⚡ 命令 | ✨ 符号 | 📄 模板 (.md)）
        const srcSetting = new obsidian.Setting(contentEl)
            .setName("内容类型")
            .setDesc(
                this.uiTab === "single"
                    ? "绑定 1 个 Obsidian 命令、直接输入 1 个符号/短文本，或绑定 1 个 .md 模板文档"
                    : "合并多个 Obsidian 命令、多个符号输入框（≥ 2 个），或绑定含多个 .md 的文件夹 / 组合多个文档"
            );
        const srcSeg = srcSetting.controlEl.createDiv({ cls: "cMenuModeSeg" });
        [
            { key: "command", label: "⚡ 命令" },
            { key: "symbol", label: "✨ 符号" },
            { key: "template", label: "📄 模板 (.md)" },
        ].forEach((opt) => {
            const b = srcSeg.createEl("button", {
                text: opt.label,
                cls: "cMenuModeSegBtn" + (this.contentType === opt.key ? " is-active" : ""),
            });
            b.addEventListener("click", () => {
                if (this.contentType === opt.key) return;
                this.contentType = opt.key;
                if (this.uiTab === "single" && opt.key === "template" && !this.templateSelection) {
                    if (scan.files.length > 0) {
                        this.templateSelection = `file:${scan.files[0].path}`;
                        this.applyAutoName(scan.files[0].basename);
                    } else {
                        this.templateSelection = "__create__";
                    }
                }
                this.render();
            });
        });

        let entryNameInput = null;
        let previewPathEl = null;

        // ==================== 象限 1：单按钮 × 命令 ====================
        if (this.uiTab === "single" && this.contentType === "command") {
            const pickDesc = this.commandId
                ? `已绑定：${this.commandOrigName || this.name || this.commandId}（${this.commandId}）`
                : "从 Obsidian 命令库中模糊搜索并选择 1 个命令";
            new obsidian.Setting(contentEl)
                .setName("选择 Obsidian 命令")
                .setDesc(pickDesc)
                .addButton((btn) => {
                    btn.setButtonText(this.commandId ? "更换命令..." : "搜索并选择命令...");
                    if (!this.commandId) btn.setCta();
                    btn.onClick(() => {
                        new GroupCommandPicker(this.plugin, (picked) => {
                            this.commandId = picked.id;
                            this.commandOrigName = picked.name;
                            this.applyAutoName(picked.name);
                            this.applyAutoIcon(picked.icon || "command");
                            this.render();
                        }, "搜索并选择一个 Obsidian 命令...").open();
                    });
                });

            new obsidian.Setting(contentEl)
                .setName("入口名称")
                .setDesc("鼠标悬停在底部按钮上时显示的提示文字（默认使用命令名，可自定义）")
                .addText((text) => {
                    entryNameInput = text;
                    text.setPlaceholder("例如：加粗 / 切换大纲")
                        .setValue(this.name)
                        .onChange((v) => (this.name = v));
                });

            new obsidian.Setting(contentEl)
                .setName("按钮显示（符号或图标名）")
                .setDesc("可使用 Lucide / cMenu 图标名（如 bold-glyph、wand-2），也支持直接输入符号字符")
                .addText((text) =>
                    text.setPlaceholder("例如：command 或 bold-glyph")
                        .setValue(this.icon)
                        .onChange((v) => (this.icon = v))
                );
        }

        // ==================== 象限 2：按钮合并 × 命令（≥ 2 个命令） ====================
        else if (this.uiTab === "merge" && this.contentType === "command") {
            new obsidian.Setting(contentEl)
                .setName("主按钮名称")
                .setDesc("鼠标悬停在底部主按钮上时显示的提示文字")
                .addText((text) =>
                    text.setPlaceholder("例如：线条与高亮 / 常用排版")
                        .setValue(this.name)
                        .onChange((v) => (this.name = v))
                );

            new obsidian.Setting(contentEl)
                .setName("主按钮显示（自动带 ◥ 角标）")
                .setDesc("可使用 underline-glyph / superscript-glyph / layers 或任意 Lucide 图标名 / 符号（留空默认取第 1 个子命令）")
                .addText((text) =>
                    text.setPlaceholder("例如：layers 或 underline-glyph")
                        .setValue(this.icon)
                        .onChange((v) => (this.icon = v))
                );

            // Quick pull from existing main bar plain commands
            const mainPlainCmds = (this.plugin.settings.menuCommands || []).filter(
                (c) =>
                    c &&
                    c !== this.existingItem &&
                    c.type !== "command-group" &&
                    c.type !== "template-branch" &&
                    !this.pulledFromMainIds.includes(c.id)
            );
            if (mainPlainCmds.length > 0) {
                let selectedId = mainPlainCmds[0].id;
                new obsidian.Setting(contentEl)
                    .setName("从底部主栏移入已有命令")
                    .setDesc("把底部主栏的普通命令按钮合并进本组（点保存后自动从主栏移入）")
                    .addDropdown((dd) => {
                        mainPlainCmds.forEach((c) => dd.addOption(c.id, c.name || c.id));
                        dd.setValue(selectedId).onChange((v) => (selectedId = v));
                    })
                    .addButton((btn) =>
                        btn.setButtonText("移入本组").onClick(() => {
                            const found = mainPlainCmds.find((c) => c.id === selectedId);
                            if (found) {
                                this.subCommands.push({
                                    id: found.id,
                                    name: found.name || found.id,
                                    icon: found.icon || "command",
                                });
                                this.pulledFromMainIds.push(found.id);
                                this.render();
                            }
                        })
                    );
            }

            new obsidian.Setting(contentEl)
                .setName("悬停子栏命令列表（至少 2 个，从左到右）")
                .setDesc("可调整顺序、直接修改显示图标与提示名，或从 Obsidian 命令库新增任意命令")
                .addButton((btn) =>
                    btn.setButtonText("+ 从命令库添加")
                        .setCta()
                        .onClick(() => {
                            new GroupCommandPicker(this.plugin, (picked) => {
                                this.subCommands.push(picked);
                                this.render();
                            }, "搜索要加入该按钮合并组的命令...").open();
                        })
                );

            const listEl = contentEl.createDiv({ cls: "cMenuInlineRows" });
            if (this.subCommands.length === 0) {
                const emptyBox = listEl.createDiv({ cls: "cMenuFolderPreviewBox" });
                emptyBox.setText("当前分组还没有命令，请从上方「移入本组」或点击「+ 从命令库添加」（至少 2 个）。");
            } else {
                const hdr = listEl.createDiv({ cls: "cMenuInlineRowHeader" });
                hdr.createSpan({ text: "图标/符号", cls: "cMenuColGlyph" });
                hdr.createSpan({ text: "显示名称（悬停提示）", cls: "cMenuColContent" });
                hdr.createSpan({ text: "操作", cls: "cMenuColAct" });

                this.subCommands.forEach((sub, idx) => {
                    const row = listEl.createDiv({ cls: "cMenuInlineRow" });

                    const previewSpan = row.createSpan({ cls: "cMenuSubItemGlyphPreview" });
                    applyButtonDisplay(previewSpan, sub.icon, "command");

                    const iconIn = row.createEl("input", {
                        type: "text",
                        cls: "cMenuColGlyph",
                        attr: { placeholder: "图标/符号", title: "子按钮图标名或符号" },
                    });
                    iconIn.value = sub.icon || "";
                    iconIn.addEventListener("input", () => {
                        sub.icon = iconIn.value;
                        applyButtonDisplay(previewSpan, sub.icon, "command");
                    });

                    const nameIn = row.createEl("input", {
                        type: "text",
                        cls: "cMenuColContent",
                        attr: { placeholder: sub.id || "命令名称", title: `命令 ID: ${sub.id}` },
                    });
                    nameIn.value = sub.name || "";
                    nameIn.addEventListener("input", () => (sub.name = nameIn.value));

                    const actBox = row.createDiv({ cls: "cMenuColAct" });
                    if (idx > 0) {
                        const upBtn = actBox.createEl("button", { text: "↑", attr: { "aria-label": "左移" } });
                        upBtn.addEventListener("click", () => {
                            const tmp = this.subCommands[idx - 1];
                            this.subCommands[idx - 1] = this.subCommands[idx];
                            this.subCommands[idx] = tmp;
                            this.render();
                        });
                    }
                    if (idx < this.subCommands.length - 1) {
                        const downBtn = actBox.createEl("button", { text: "↓", attr: { "aria-label": "右移" } });
                        downBtn.addEventListener("click", () => {
                            const tmp = this.subCommands[idx + 1];
                            this.subCommands[idx + 1] = this.subCommands[idx];
                            this.subCommands[idx] = tmp;
                            this.render();
                        });
                    }
                    const ejectBtn = actBox.createEl("button", { text: "移出", attr: { "aria-label": "移出到底部主栏" } });
                    ejectBtn.addEventListener("click", () => {
                        const [removed] = this.subCommands.splice(idx, 1);
                        if (removed) {
                            this.ejectedToMain.push({
                                id: removed.id,
                                name: removed.name || removed.id,
                                icon: removed.icon || "command",
                                enabled: true,
                            });
                        }
                        this.render();
                    });
                    const delBtn = actBox.createEl("button", { text: "删", attr: { "aria-label": "删除" } });
                    delBtn.addEventListener("click", () => {
                        this.subCommands.splice(idx, 1);
                        this.render();
                    });
                });
            }
        }

        // ==================== 象限 3：单按钮 × 直接打符号 ====================
        else if (this.uiTab === "single" && this.contentType === "symbol") {
            new obsidian.Setting(contentEl)
                .setName("入口名称")
                .setDesc("鼠标悬停在底部按钮上时显示的提示文字")
                .addText((text) => {
                    entryNameInput = text;
                    text.setPlaceholder("例如：竖折 / 书名号")
                        .setValue(this.name)
                        .onChange((v) => (this.name = v));
                });

            new obsidian.Setting(contentEl)
                .setName("按钮显示（符号或图标名）")
                .setDesc("直接输符号（如 ↳、α、≈）即直显该字符；也可填 Lucide 图标名（留空自动取内容前 1~2 字）")
                .addText((text) =>
                    text.setPlaceholder("例如：↳ 或 corner-down-right")
                        .setValue(this.icon)
                        .onChange((v) => (this.icon = v))
                );

            new obsidian.Setting(contentEl)
                .setName("插入内容")
                .setDesc("原样插入光标处，支持 {{selection}}、{{cursor}}、{{date}}、{{time}}、{{title}}")
                .addTextArea((ta) => {
                    ta.setPlaceholder("例如：↳ 或 【{{selection}}{{cursor}}】")
                        .setValue(this.content)
                        .onChange((v) => (this.content = v));
                    ta.inputEl.rows = 3;
                    ta.inputEl.style.width = "240px";
                });
        }

        // ==================== 象限 2：单按钮 × 选模板 (.md)（仅单文档，绝不列文件夹） ====================
        else if (this.uiTab === "single" && this.contentType === "template") {
            if (!this.templateSelection || this.templateSelection.startsWith("folder:")) {
                if (scan.files.length > 0) {
                    this.templateSelection = `file:${scan.files[0].path}`;
                    this.applyAutoName(scan.files[0].basename);
                } else {
                    this.templateSelection = "__create__";
                }
            }

            const banner = contentEl.createDiv({ cls: "cMenuRootHintBanner" });
            banner.createSpan({ text: `当前模板文件夹：${rootPath || "/ (库根目录)"}` });
            banner.createSpan({
                cls: "cMenuRootHintMeta",
                text: scan.exists
                    ? `已识别 ${scan.files.length} 个 .md 文档`
                    : "该文件夹尚未创建，新建文档时会自动创建",
            });

            const docSetting = new obsidian.Setting(contentEl)
                .setName("选择模板文档")
                .setDesc("单按钮只能绑定单个 .md 文档（一步直插），或新建文档直接填写正文保存");
            const selectEl = docSetting.controlEl.createEl("select", { cls: "dropdown cMenuTemplateSelect" });
            populateTemplateSelectOptions(selectEl, scan, rootPath, this.templateSelection, false);

            selectEl.addEventListener("change", () => {
                this.templateSelection = selectEl.value;
                if (this.templateSelection.startsWith("file:")) {
                    const p = this.templateSelection.slice(5);
                    this.applyAutoName(p.split("/").pop().replace(/\.md$/i, ""));
                }
                this.render();
            });

            if (this.templateSelection.startsWith("file:")) {
                const targetPath = this.templateSelection.slice(5);
                if (targetPath && this.app.vault.getAbstractFileByPath(targetPath) instanceof obsidian.TFile) {
                    docSetting.addButton((btn) =>
                        btn.setButtonText("打开编辑")
                            .setTooltip(`在编辑器中打开 ${targetPath}`)
                            .onClick(async () => {
                                this.close();
                                await openMarkdownFileInEditor(this.app, targetPath, true);
                            })
                    );
                }
            }

            if (this.templateSelection === "__create__") {
                const newDocSetting = new obsidian.Setting(contentEl)
                    .setName("新模板名称")
                    .setDesc("输入文件名（可带子目录，如 科研/实验记录），自动补 .md")
                    .addText((text) =>
                        text.setPlaceholder("例如：实验记录")
                            .setValue(this.newDocName)
                            .onChange((v) => {
                                this.newDocName = v;
                                const clean = normalizeVaultPath(v).replace(/\.md$/i, "");
                                const fullPreview = clean
                                    ? (rootPath ? `${rootPath}/${clean}.md` : `${clean}.md`)
                                    : (rootPath ? `${rootPath}/新模板.md` : "新模板.md");
                                if (previewPathEl) {
                                    previewPathEl.textContent = `保存路径：${fullPreview}`;
                                }
                                if (clean) {
                                    const base = clean.split("/").pop();
                                    const prevAuto = this.lastAutoName;
                                    if (!this.name.trim() || this.name.trim() === prevAuto) {
                                        this.name = base;
                                        this.lastAutoName = base;
                                        if (entryNameInput) entryNameInput.setValue(base);
                                    }
                                }
                            })
                    );
                const cleanInit = normalizeVaultPath(this.newDocName).replace(/\.md$/i, "");
                const initFull = cleanInit
                    ? (rootPath ? `${rootPath}/${cleanInit}.md` : `${cleanInit}.md`)
                    : (rootPath ? `${rootPath}/新模板.md` : "新模板.md");
                previewPathEl = newDocSetting.descEl.createDiv({
                    cls: "cMenuNewDocPathPreview",
                    text: `保存路径：${initFull}`,
                });

                new obsidian.Setting(contentEl)
                    .setName("模板正文（可选）")
                    .setDesc("直接填好内容点保存即写入 .md 文件；留空点保存则建档后自动在 Obsidian 打开编辑")
                    .addTextArea((ta) => {
                        ta.setPlaceholder("可选：输入多行 Markdown / Callout / {{selection}} / {{cursor}}...")
                            .setValue(this.newDocBody)
                            .onChange((v) => (this.newDocBody = v));
                        ta.inputEl.rows = 4;
                        ta.inputEl.style.width = "260px";
                    });
            }

            new obsidian.Setting(contentEl)
                .setName("入口名称")
                .setDesc("鼠标悬停在底部按钮上时显示的提示文字")
                .addText((text) => {
                    entryNameInput = text;
                    text.setPlaceholder("例如：双列对比卡片")
                        .setValue(this.name)
                        .onChange((v) => (this.name = v));
                });

            new obsidian.Setting(contentEl)
                .setName("按钮显示（符号或图标名）")
                .setDesc("支持直接输符号/emoji，或填 Lucide 图标名（如 file-text）")
                .addText((text) =>
                    text.setPlaceholder("file-text")
                        .setValue(this.icon)
                        .onChange((v) => (this.icon = v))
                );
        }

        // ==================== 象限 3：按钮合并 × 直接打符号（多个直接输入框，≥ 2 个） ====================
        else if (this.uiTab === "merge" && this.contentType === "symbol") {
            new obsidian.Setting(contentEl)
                .setName("主按钮名称")
                .setDesc("鼠标悬停在底部主按钮上时显示的提示文字")
                .addText((text) =>
                    text.setPlaceholder("例如：常用数学符号")
                        .setValue(this.name)
                        .onChange((v) => (this.name = v))
                );

            new obsidian.Setting(contentEl)
                .setName("主按钮显示（自动带 ◥ 角标）")
                .setDesc("直接输符号（如 Ω、↳）或 Lucide 图标名（留空默认取第 1 个子按钮）")
                .addText((text) =>
                    text.setPlaceholder("例如：Ω 或 sparkles")
                        .setValue(this.icon)
                        .onChange((v) => (this.icon = v))
                );

            new obsidian.Setting(contentEl)
                .setName("符号输入框列表（至少 2 个）")
                .setDesc("每行对应 1 个横向子按钮，直接在下方输入即可；单个符号请切回「单按钮」")
                .addButton((btn) =>
                    btn.setButtonText("+ 添加符号框")
                        .setCta()
                        .onClick(() => {
                            this.mergeSymRows.push({
                                id: `sub-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
                                name: "",
                                icon: "",
                                content: "",
                            });
                            this.render();
                        })
                );

            const rowsWrap = contentEl.createDiv({ cls: "cMenuInlineRows" });
            const hdr = rowsWrap.createDiv({ cls: "cMenuInlineRowHeader" });
            hdr.createSpan({ text: "显示", cls: "cMenuColGlyph" });
            hdr.createSpan({ text: "插入内容（必填）", cls: "cMenuColContent" });
            hdr.createSpan({ text: "提示名（可选）", cls: "cMenuColName" });
            hdr.createSpan({ text: "操作", cls: "cMenuColAct" });

            this.mergeSymRows.forEach((row, idx) => {
                const rEl = rowsWrap.createDiv({ cls: "cMenuInlineRow" });
                const glyphIn = rEl.createEl("input", {
                    type: "text",
                    cls: "cMenuColGlyph",
                    attr: { placeholder: "α", title: "子按钮显示符号或图标名" },
                });
                glyphIn.value = row.icon || "";
                glyphIn.addEventListener("input", () => (row.icon = glyphIn.value));

                const contentIn = rEl.createEl("input", {
                    type: "text",
                    cls: "cMenuColContent",
                    attr: { placeholder: `符号 ${idx + 1}（支持 {{selection}}）` },
                });
                contentIn.value = row.content || "";
                contentIn.addEventListener("input", () => (row.content = contentIn.value));

                const nameIn = rEl.createEl("input", {
                    type: "text",
                    cls: "cMenuColName",
                    attr: { placeholder: "悬停提示" },
                });
                nameIn.value = row.name || "";
                nameIn.addEventListener("input", () => (row.name = nameIn.value));

                const actBox = rEl.createDiv({ cls: "cMenuColAct" });
                if (idx > 0) {
                    const up = actBox.createEl("button", { text: "↑", attr: { "aria-label": "上移" } });
                    up.addEventListener("click", () => {
                        const t = this.mergeSymRows[idx - 1];
                        this.mergeSymRows[idx - 1] = this.mergeSymRows[idx];
                        this.mergeSymRows[idx] = t;
                        this.render();
                    });
                }
                if (idx < this.mergeSymRows.length - 1) {
                    const dn = actBox.createEl("button", { text: "↓", attr: { "aria-label": "下移" } });
                    dn.addEventListener("click", () => {
                        const t = this.mergeSymRows[idx + 1];
                        this.mergeSymRows[idx + 1] = this.mergeSymRows[idx];
                        this.mergeSymRows[idx] = t;
                        this.render();
                    });
                }
                const del = actBox.createEl("button", { text: "删", attr: { "aria-label": "删除" } });
                if (this.mergeSymRows.length <= 2) {
                    del.disabled = true;
                }
                del.addEventListener("click", () => {
                    if (this.mergeSymRows.length <= 2) return;
                    this.mergeSymRows.splice(idx, 1);
                    this.render();
                });
            });
        }

        // ==================== 象限 4：按钮合并 × 选模板 (.md)（选文件夹 或 手动多槽位） ====================
        else {
            const tplSrcSetting = new obsidian.Setting(contentEl)
                .setName("多模板来源")
                .setDesc("选一个含多个 .md 的文件夹（自动同步），或手动组合多个 .md 文档（≥ 2 个）");
            const tplSrcSeg = tplSrcSetting.controlEl.createDiv({ cls: "cMenuModeSeg" });
            [
                { key: "folder", label: "选文件夹（自动同步）" },
                { key: "manual", label: "手动选多个文档" },
            ].forEach((opt) => {
                const b = tplSrcSeg.createEl("button", {
                    text: opt.label,
                    cls: "cMenuModeSegBtn" + (this.mergeTplSource === opt.key ? " is-active" : ""),
                });
                b.addEventListener("click", () => {
                    this.mergeTplSource = opt.key;
                    this.render();
                });
            });

            if (this.mergeTplSource === "folder") {
                const banner = contentEl.createDiv({ cls: "cMenuRootHintBanner" });
                banner.createSpan({ text: `模板根目录：${rootPath || "/ (库根目录)"}` });
                banner.createSpan({
                    cls: "cMenuRootHintMeta",
                    text: `悬停主按钮即横向展开该目录内所有 .md 子按钮（点击钉住）`,
                });

                const dirSetting = new obsidian.Setting(contentEl)
                    .setName("选择模板文件夹")
                    .setDesc("需选择包含至少 2 个文档/子目录的文件夹；新增或删除 .md 时子按钮自动同步");
                const dirSelect = dirSetting.controlEl.createEl("select", { cls: "dropdown cMenuTemplateSelect" });
                populateFolderOnlySelectOptions(this.app, dirSelect, scan, rootPath, this.folderPath);
                this.folderPath = normalizeVaultPath(dirSelect.value);

                dirSelect.addEventListener("change", () => {
                    this.folderPath = normalizeVaultPath(dirSelect.value);
                    const folderLabel = this.folderPath ? this.folderPath.split("/").pop() : "全部模板";
                    this.applyAutoName(folderLabel);
                    this.render();
                });

                const info = getFolderDirectSummary(this.app, this.folderPath);
                const previewBox = contentEl.createDiv({ cls: "cMenuFolderPreviewBox" });
                if (info.total < 2) {
                    previewBox.addClass("is-warn");
                    previewBox.setText(`⚠ 当前文件夹仅含 ${info.total} 项（需 ≥ 2 个模板文档或子目录，单个模板请用「单按钮」）`);
                } else {
                    const labels = [
                        ...info.files.map((f) => f.basename),
                        ...info.subfolders.map((d) => `📁 ${d.name} ▸`),
                    ];
                    previewBox.setText(`将展开 ${info.total} 个横向子按钮：${labels.slice(0, 8).join(" · ")}${labels.length > 8 ? ` 等共 ${labels.length} 项` : ""}`);
                }

                new obsidian.Setting(contentEl)
                    .setName("主按钮名称")
                    .setDesc("鼠标悬停在底部主按钮上时显示的提示文字")
                    .addText((text) => {
                        entryNameInput = text;
                        text.setPlaceholder("例如：分支与对比")
                            .setValue(this.name)
                            .onChange((v) => (this.name = v));
                    });

                new obsidian.Setting(contentEl)
                    .setName("主按钮显示（自动带 ◥ 角标）")
                    .setDesc("支持直接输符号/emoji，或填 Lucide 图标名（如 git-branch）")
                    .addText((text) =>
                        text.setPlaceholder("git-branch")
                            .setValue(this.icon)
                            .onChange((v) => (this.icon = v))
                    );

                new obsidian.Setting(contentEl)
                    .setName("单层最大显示数量")
                    .setDesc("填 0 表示不限制；超过该数量会自动折叠到「更多 ▸」按钮")
                    .addText((text) =>
                        text.setPlaceholder("0")
                            .setValue(String(this.maxItems))
                            .onChange((v) => {
                                const n = parseInt(v, 10);
                                this.maxItems = Number.isFinite(n) && n > 0 ? n : 0;
                            })
                    );
            } else {
                new obsidian.Setting(contentEl)
                    .setName("主按钮名称")
                    .setDesc("鼠标悬停在底部主按钮上时显示的提示文字")
                    .addText((text) =>
                        text.setPlaceholder("例如：常用复杂模板")
                            .setValue(this.name)
                            .onChange((v) => (this.name = v))
                    );

                new obsidian.Setting(contentEl)
                    .setName("主按钮显示（自动带 ◥ 角标）")
                    .setDesc("直接输符号或 Lucide 图标名（如 files、layers）")
                    .addText((text) =>
                        text.setPlaceholder("files")
                            .setValue(this.icon)
                            .onChange((v) => (this.icon = v))
                    );

                new obsidian.Setting(contentEl)
                    .setName("多模板槽位（至少 2 个 .md）")
                    .setDesc("每个槽位可选择已有 .md 文档，或选「➕ 新建模板文档...」直接填正文保存")
                    .addButton((btn) =>
                        btn.setButtonText("+ 添加模板槽位")
                            .setCta()
                            .onClick(() => {
                                this.mergeTplRows.push({
                                    id: `sub-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
                                    name: "",
                                    icon: "",
                                    templateSelection: scan.files.length > 0 ? `file:${scan.files[0].path}` : "__create__",
                                    newDocName: "",
                                    newDocBody: "",
                                });
                                this.render();
                            })
                    );

                const slotsWrap = contentEl.createDiv({ cls: "cMenuInlineRows" });
                this.mergeTplRows.forEach((slot, idx) => {
                    if (!slot.templateSelection) {
                        slot.templateSelection = scan.files[idx]
                            ? `file:${scan.files[idx].path}`
                            : (scan.files[0] ? `file:${scan.files[0].path}` : "__create__");
                    }
                    const card = slotsWrap.createDiv({ cls: "cMenuInlineSlotCard" });
                    const topRow = card.createDiv({ cls: "cMenuInlineRow" });

                    const glyphIn = topRow.createEl("input", {
                        type: "text",
                        cls: "cMenuColGlyph",
                        attr: { placeholder: "短名/图标", title: "子按钮显示文字或图标" },
                    });
                    glyphIn.value = slot.icon || "";
                    glyphIn.addEventListener("input", () => (slot.icon = glyphIn.value));

                    const sel = topRow.createEl("select", { cls: "dropdown cMenuColSelect" });
                    populateTemplateSelectOptions(sel, scan, rootPath, slot.templateSelection, false);
                    sel.addEventListener("change", () => {
                        slot.templateSelection = sel.value;
                        if (sel.value.startsWith("file:") && !slot.name.trim()) {
                            slot.name = sel.value.slice(5).split("/").pop().replace(/\.md$/i, "");
                        }
                        this.render();
                    });

                    const actBox = topRow.createDiv({ cls: "cMenuColAct" });
                    if (idx > 0) {
                        const up = actBox.createEl("button", { text: "↑", attr: { "aria-label": "上移" } });
                        up.addEventListener("click", () => {
                            const t = this.mergeTplRows[idx - 1];
                            this.mergeTplRows[idx - 1] = this.mergeTplRows[idx];
                            this.mergeTplRows[idx] = t;
                            this.render();
                        });
                    }
                    if (idx < this.mergeTplRows.length - 1) {
                        const dn = actBox.createEl("button", { text: "↓", attr: { "aria-label": "下移" } });
                        dn.addEventListener("click", () => {
                            const t = this.mergeTplRows[idx + 1];
                            this.mergeTplRows[idx + 1] = this.mergeTplRows[idx];
                            this.mergeTplRows[idx] = t;
                            this.render();
                        });
                    }
                    const del = actBox.createEl("button", { text: "删", attr: { "aria-label": "删除" } });
                    if (this.mergeTplRows.length <= 2) del.disabled = true;
                    del.addEventListener("click", () => {
                        if (this.mergeTplRows.length <= 2) return;
                        this.mergeTplRows.splice(idx, 1);
                        this.render();
                    });

                    if (slot.templateSelection === "__create__") {
                        const subCreate = card.createDiv({ cls: "cMenuInlineSlotCreate" });
                        const fnIn = subCreate.createEl("input", {
                            type: "text",
                            attr: { placeholder: `新模板 ${idx + 1} 文件名（自动存入 ${rootPath || "/"}/）` },
                        });
                        fnIn.value = slot.newDocName || "";
                        fnIn.addEventListener("input", () => (slot.newDocName = fnIn.value));

                        const bdIn = subCreate.createEl("textarea", {
                            attr: { rows: "2", placeholder: "可选：直接填模板正文并保存；留空则建档后自动打开编辑" },
                        });
                        bdIn.value = slot.newDocBody || "";
                        bdIn.addEventListener("input", () => (slot.newDocBody = bdIn.value));
                    }
                });
            }
        }

        // Bottom Save / Cancel buttons
        new obsidian.Setting(contentEl)
            .addButton((btn) =>
                btn.setButtonText("保存")
                    .setCta()
                    .onClick(async () => {
                        const item = this.existingItem || {
                            id: "",
                            enabled: true,
                        };
                        let fileToOpenAfterClose = null;

                        if (this.uiTab === "single" && this.contentType === "command") {
                            if (!this.commandId || !this.commandId.trim()) {
                                new obsidian.Notice("请先搜索并选择一个 Obsidian 命令");
                                return;
                            }
                            delete item.type;
                            delete item.branchMode;
                            delete item.sourceType;
                            delete item.content;
                            delete item.filePath;
                            delete item.folderPath;
                            delete item.maxItems;
                            delete item.subItems;
                            delete item.subCommands;
                            item.id = this.commandId.trim();
                            item.name = this.name.trim() || this.commandOrigName || item.id;
                            item.icon = this.icon.trim() || "command";
                        } else if (this.uiTab === "merge" && this.contentType === "command") {
                            if (this.subCommands.length < 2) {
                                new obsidian.Notice("按钮合并至少需要 2 个命令；单个命令请切回「单按钮」");
                                return;
                            }
                            if (this.pulledFromMainIds.length > 0) {
                                this.plugin.settings.menuCommands = this.plugin.settings.menuCommands.filter(
                                    (c) => !(c && c !== this.existingItem && c.type !== "command-group" && c.type !== "template-branch" && this.pulledFromMainIds.includes(c.id))
                                );
                            }
                            if (this.ejectedToMain.length > 0) {
                                this.ejectedToMain.forEach((ej) => {
                                    this.plugin.settings.menuCommands.push(ej);
                                });
                            }
                            const cleanedCmds = this.subCommands.map((s) => ({
                                id: s.id,
                                name: (s.name || "").trim() || s.id,
                                icon: (s.icon || "").trim() || "command",
                            }));
                            delete item.branchMode;
                            delete item.sourceType;
                            delete item.content;
                            delete item.filePath;
                            delete item.folderPath;
                            delete item.maxItems;
                            delete item.subItems;
                            if (!item.id || !String(item.id).startsWith("cmenu-group:")) {
                                item.id = `cmenu-group:${Date.now()}`;
                            }
                            item.type = "command-group";
                            item.name = this.name.trim() || "命令分组";
                            item.icon = this.icon.trim() || cleanedCmds[0].icon || "layers";
                            item.subCommands = cleanedCmds;
                        } else {
                            // template-branch (4 quadrants: single/merge x symbol/template)
                            delete item.subCommands;
                            if (!item.id || !String(item.id).startsWith("cmenu-branch:")) {
                                item.id = `cmenu-branch:${Date.now()}`;
                            }
                            item.type = "template-branch";

                            if (this.uiTab === "single" && this.contentType === "symbol") {
                                if (!this.content || this.content.length === 0) {
                                    new obsidian.Notice("请输入要插入的符号或内容");
                                    return;
                                }
                                item.branchMode = "single";
                                item.sourceType = "inline";
                                item.name = this.name.trim() || (this.icon.trim() || "快捷符号");
                                item.icon = this.icon.trim() || (this.content.trim().slice(0, 2) || "sparkles");
                                item.content = this.content;
                                item.filePath = "";
                            } else if (this.uiTab === "single" && this.contentType === "template") {
                                if (this.templateSelection === "__create__") {
                                    const rawNewName = (this.newDocName || "").trim();
                                    if (!rawNewName) {
                                        new obsidian.Notice("请先输入新模板名称");
                                        return;
                                    }
                                    try {
                                        const res = await createNewTemplateFile(this.app, rootPath, rawNewName, this.newDocBody);
                                        item.branchMode = "single";
                                        item.sourceType = "file";
                                        item.filePath = normalizeVaultPath(res.file.path);
                                        item.name = this.name.trim() || res.file.basename;
                                        item.icon = this.icon.trim() || "file-text";
                                        if (!res.hasCustomBody) {
                                            fileToOpenAfterClose = res.file;
                                        }
                                    } catch (err) {
                                        new obsidian.Notice("新建模板失败：" + (err && err.message ? err.message : String(err)));
                                        return;
                                    }
                                } else if (this.templateSelection && this.templateSelection.startsWith("file:")) {
                                    const fp = normalizeVaultPath(this.templateSelection.slice(5));
                                    if (!fp) {
                                        new obsidian.Notice("请选择一个 .md 模板文档");
                                        return;
                                    }
                                    const base = fp.split("/").pop().replace(/\.md$/i, "");
                                    item.branchMode = "single";
                                    item.sourceType = "file";
                                    item.filePath = fp;
                                    item.name = this.name.trim() || base;
                                    item.icon = this.icon.trim() || "file-text";
                                } else {
                                    new obsidian.Notice("单按钮模板只能选择单个 .md 文档或新建文档");
                                    return;
                                }
                            } else if (this.uiTab === "merge" && this.contentType === "symbol") {
                                const validRows = this.mergeSymRows.filter((r) => (r.content || "").length > 0);
                                if (validRows.length < 2) {
                                    new obsidian.Notice("按钮合并至少需要填写 2 个符号；单个符号请切回「单按钮」");
                                    return;
                                }
                                const cleanedSubs = validRows.map((r, i) => {
                                    const glyph = (r.icon || "").trim() || r.content.trim().slice(0, 2) || "sparkles";
                                    return {
                                        id: r.id || `sub-${Date.now()}-${i}`,
                                        name: (r.name || "").trim() || glyph || `符号 ${i + 1}`,
                                        icon: glyph,
                                        sourceType: "inline",
                                        content: r.content,
                                        filePath: "",
                                    };
                                });
                                item.branchMode = "group";
                                item.name = this.name.trim() || "常用符号组";
                                item.icon = this.icon.trim() || cleanedSubs[0].icon || "sparkles";
                                item.subItems = cleanedSubs;
                            } else {
                                // merge + template
                                if (this.mergeTplSource === "folder") {
                                    const dir = normalizeVaultPath(this.folderPath);
                                    const info = getFolderDirectSummary(this.app, dir);
                                    if (info.total < 2) {
                                        new obsidian.Notice("该文件夹内模板不足 2 个；单个模板请用「单按钮」，或先往该文件夹添加文档");
                                        return;
                                    }
                                    const folderLabel = dir ? dir.split("/").pop() : "模板分支";
                                    item.branchMode = "folder";
                                    item.folderPath = dir;
                                    item.maxItems = this.maxItems;
                                    item.name = this.name.trim() || folderLabel;
                                    item.icon = this.icon.trim() || "git-branch";
                                } else {
                                    if (this.mergeTplRows.length < 2) {
                                        new obsidian.Notice("按钮合并至少需要 2 个模板文档");
                                        return;
                                    }
                                    const builtSubs = [];
                                    for (let i = 0; i < this.mergeTplRows.length; i++) {
                                        const slot = this.mergeTplRows[i];
                                        let fp = "";
                                        let baseName = "";
                                        if (slot.templateSelection === "__create__") {
                                            const rawN = (slot.newDocName || "").trim();
                                            if (!rawN) {
                                                new obsidian.Notice(`请为第 ${i + 1} 个模板槽位输入新文档名称`);
                                                return;
                                            }
                                            try {
                                                const res = await createNewTemplateFile(this.app, rootPath, rawN, slot.newDocBody);
                                                fp = normalizeVaultPath(res.file.path);
                                                baseName = res.file.basename;
                                                if (!res.hasCustomBody && !fileToOpenAfterClose) {
                                                    fileToOpenAfterClose = res.file;
                                                }
                                            } catch (err) {
                                                new obsidian.Notice(`第 ${i + 1} 个槽位新建失败：` + (err && err.message ? err.message : String(err)));
                                                return;
                                            }
                                        } else if (slot.templateSelection && slot.templateSelection.startsWith("file:")) {
                                            fp = normalizeVaultPath(slot.templateSelection.slice(5));
                                            baseName = fp.split("/").pop().replace(/\.md$/i, "");
                                        } else {
                                            new obsidian.Notice(`请为第 ${i + 1} 个模板槽位选择 .md 文档`);
                                            return;
                                        }
                                        builtSubs.push({
                                            id: slot.id || `sub-${Date.now()}-${i}`,
                                            name: (slot.name || "").trim() || baseName || `模板 ${i + 1}`,
                                            icon: (slot.icon || "").trim() || baseName.slice(0, 4) || "file-text",
                                            sourceType: "file",
                                            content: "",
                                            filePath: fp,
                                        });
                                    }
                                    item.branchMode = "group";
                                    item.name = this.name.trim() || "常用模板组";
                                    item.icon = this.icon.trim() || "files";
                                    item.subItems = builtSubs;
                                }
                            }
                        }

                        if (typeof item.enabled === "undefined") item.enabled = true;
                        await this.onSave(item);
                        this.close();
                        if (fileToOpenAfterClose) {
                            await openMarkdownFileInEditor(this.app, fileToOpenAfterClose, true);
                        }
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
const TemplateBranchModal = UnifiedButtonModal;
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
                .setButtonText("+ 符号 / 模板")
                .setTooltip("添加单按钮或多按钮（各自均支持直接打符号或选模板 .md）")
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
    target_version = "1.2.1"
    target_author = "SkyWanderD506 (based on cMenu by Chetachi)"
    target_author_url = "https://github.com/SkyWanderD506"
    target_desc = "cMenu neo：深度汉化与增强改造版，提供三合一 2×3 统一添加入口（单按钮/按钮合并 × 命令/符号/模板 .md）、全局模板文件夹扫描与新建、悬停展开/点击钉住双态子栏、双栏单窗格居中跟随、状态栏实时调高浮窗，内置 5 种多级横向分支与对比（零外部CSS依赖）、波浪线/竖折定制图标与高亮颜色自定义。"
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
