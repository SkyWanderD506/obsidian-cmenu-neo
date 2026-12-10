"""Idempotent patch script adding:
1. Built-in wavy underline command (cmenu-neo:wavy) with custom wavy-glyph SVG icon.
2. Configurable highlight color in settings (color picker + soft presets + reset) applied live.
3. Hover-to-expand Command Group entries (type: "command-group") with full UI management:
   - Create / edit / delete / toggle / drag-reorder groups in settings.
   - Inside CommandGroupModal: add from Obsidian command library, pull existing main-bar
     commands into the group, move items up/down to reorder hover subbar, eject back to main bar.
4. Initial grouped layout per user preference:
   - [上下标] group: 上标, 下标
   - [线条与高亮] group: 下划线, 删除线, 波浪线, 高亮
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

GROUPS_MARKER = "/* CMENU_LOCAL_GROUPS_PATCH_V3 */"
CSS_MARKER = "/* CMENU_LOCAL_GROUPS_CSS_V3 */"

EXTRA_CSS = r"""
/* CMENU_LOCAL_GROUPS_CSS_V3 */
#cMenuModalBar .cMenuGroupWrap {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}

#cMenuModalBar .cMenuGroupBtn::after,
#cMenuModalBar .cMenuBranchFolderBtn::after {
  content: "";
  position: absolute;
  top: 2px;
  right: 2px;
  width: 0;
  height: 0;
  border-style: solid;
  border-width: 0 6px 6px 0;
  border-color: transparent var(--text-muted) transparent transparent;
  opacity: 0.72;
  transition: border-color 120ms ease, opacity 120ms ease;
}

#cMenuModalBar .cMenuBranchFolderBtn {
  position: relative;
}

#cMenuModalBar .cMenuGroupWrap:hover .cMenuGroupBtn::after,
#cMenuModalBar .cMenuGroupWrap.is-pinned .cMenuGroupBtn::after,
#cMenuModalBar .cMenuBranchFolderBtn:hover::after {
  border-color: transparent var(--interactive-accent) transparent transparent;
  opacity: 1;
}

#cMenuModalBar .cMenuGroupWrap.is-pinned .cMenuGroupBtn {
  background-color: var(--background-secondary);
}

#cMenuModalBar .cMenuHoverSubbar {
  position: absolute;
  bottom: calc(100% + 8px);
  left: 50%;
  transform: translateX(-50%);
  display: none;
  flex-direction: row;
  align-items: center;
  gap: 2px;
  padding: 3px;
  border-radius: 6px;
  background-color: var(--background-primary-alt);
  border: 1px solid var(--background-modifier-border);
  box-shadow: 0px 4px 18px rgba(0, 0, 0, 0.18);
  z-index: calc(var(--layer-status-bar) + 5);
  white-space: nowrap;
}

#cMenuModalBar.cMenuGlassAesthetic .cMenuHoverSubbar {
  background-color: hsla(0, 0%, 100%, 0.12);
  backdrop-filter: blur(8px);
}

#cMenuModalBar .cMenuHoverSubbar.is-open {
  display: flex;
}

/* Invisible hover bridge so moving mouse from main icon to subbar never flickers */
#cMenuModalBar .cMenuHoverSubbar::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  top: 100%;
  height: 10px;
}

.cMenuColorSwatches {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-right: 6px;
}

.cMenuColorSwatch {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  border: 1px solid var(--background-modifier-border);
  cursor: pointer;
  padding: 0;
  min-width: 20px;
}

.cMenuColorSwatch:hover {
  transform: scale(1.15);
}

.cMenuGroupSubItem {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 8px;
  border-bottom: 1px solid var(--background-modifier-border);
  gap: 8px;
}

.cMenuGroupSubItemTitle {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.cMenuGroupSubItemActions {
  display: flex;
  align-items: center;
  gap: 4px;
}

/* Settings list native drag-and-drop & row preview */
.cMenuSettingsTabsContainer .setting-item.cMenuCommandItem {
  display: flex;
  align-items: center;
  padding: 10px 8px;
  cursor: default;
  transition: background-color 120ms ease;
  border-top: 2px solid transparent;
  border-bottom: 2px solid transparent;
}

.cMenuSettingsTabsContainer .setting-item.cMenuCommandItem:hover {
  background-color: var(--background-secondary);
  border-radius: 6px;
}

.cMenuSettingsTabsContainer .setting-item.cMenuCommandItem.is-dragging {
  opacity: 0.4;
}

.cMenuSettingsTabsContainer .setting-item.cMenuCommandItem.cMenu-drop-before {
  border-top-color: var(--interactive-accent);
}

.cMenuSettingsTabsContainer .setting-item.cMenuCommandItem.cMenu-drop-after {
  border-bottom-color: var(--interactive-accent);
}

.cMenuDragHandle {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: grab;
  color: var(--text-muted);
  margin-right: 8px;
  padding: 4px 2px;
  flex-shrink: 0;
}

.cMenuDragHandle:active {
  cursor: grabbing;
}

.cMenuDragHandle svg {
  width: 16px;
  height: 16px;
}

.cMenuRowIconPreview {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  margin-right: 10px;
  border-radius: 4px;
  background-color: var(--background-primary-alt);
  border: 1px solid var(--background-modifier-border);
  color: var(--text-normal);
  flex-shrink: 0;
}

.cMenuRowIconPreview svg {
  width: 15px;
  height: 15px;
}

.cMenuOrderBtn {
  padding: 2px 7px !important;
  min-width: 26px;
  font-size: 12px;
}

/* ==========================================================================
   Built-in Branch & Comparison Callout Styles (Self-contained for sharing)
   Supports: [!mind], [!branch], [!fork], [!brace], [!compare]
   ========================================================================== */
.callout[data-callout="branch"],
.callout[data-callout="mind"],
.callout[data-callout="fork"],
.callout[data-callout="brace"] {
  --branch-line-color: color-mix(in srgb, var(--text-muted) 72%, var(--background-primary));
  --branch-bg: var(--background-secondary);
  --branch-border: var(--background-modifier-border);
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: flex-start;
  gap: 0;
  padding: 12px 14px;
  margin: 1em 0;
  background: transparent;
  border: none;
  border-radius: 8px;
  overflow-x: auto;
}

.callout[data-callout="branch"] > .callout-title,
.callout[data-callout="mind"] > .callout-title,
.callout[data-callout="fork"] > .callout-title,
.callout[data-callout="brace"] > .callout-title {
  flex: 0 0 auto;
  align-self: center;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8px 14px;
  margin: 0;
  max-width: 220px;
  background-color: var(--branch-bg);
  border: 1.5px solid var(--branch-border);
  border-radius: 8px;
  color: var(--text-normal);
  font-weight: 600;
  line-height: 1.45;
  text-align: left;
  position: relative;
}

.callout[data-callout="branch"] > .callout-title > .callout-icon,
.callout[data-callout="mind"] > .callout-title > .callout-icon,
.callout[data-callout="fork"] > .callout-title > .callout-icon,
.callout[data-callout="brace"] > .callout-title > .callout-icon {
  display: none;
}

.callout[data-callout="branch"] > .callout-title:has(> .callout-title-inner:empty),
.callout[data-callout="mind"] > .callout-title:has(> .callout-title-inner:empty),
.callout[data-callout="fork"] > .callout-title:has(> .callout-title-inner:empty),
.callout[data-callout="brace"] > .callout-title:has(> .callout-title-inner:empty) {
  display: none;
}

.callout[data-callout="branch"] > .callout-content,
.callout[data-callout="mind"] > .callout-content,
.callout[data-callout="fork"] > .callout-content,
.callout[data-callout="brace"] > .callout-content {
  flex: 0 0 auto;
  padding: 0;
  margin: 0;
  border: none;
  background: transparent;
  overflow: visible;
}

.callout[data-callout="branch"] > .callout-content > ul,
.callout[data-callout="mind"] > .callout-content > ul,
.callout[data-callout="fork"] > .callout-content > ul,
.callout[data-callout="brace"] > .callout-content > ul {
  list-style: none !important;
  margin: 0 !important;
  padding: 0 !important;
  position: relative;
}

/* Hide Obsidian's built-in indentation vertical guide lines inside branch callouts */
.callout[data-callout="branch"] ul::before,
.callout[data-callout="mind"] ul::before,
.callout[data-callout="fork"] ul::before,
.callout[data-callout="brace"] ul::before,
.callout[data-callout="compare"] ul::before {
  display: none !important;
}

.callout[data-callout="branch"] .list-bullet,
.callout[data-callout="mind"] .list-bullet,
.callout[data-callout="fork"] .list-bullet,
.callout[data-callout="brace"] .list-bullet,
.callout[data-callout="compare"] .list-bullet,
.callout[data-callout="branch"] .list-collapse-indicator,
.callout[data-callout="mind"] .list-collapse-indicator,
.callout[data-callout="fork"] .list-collapse-indicator,
.callout[data-callout="brace"] .list-collapse-indicator,
.callout[data-callout="compare"] .list-collapse-indicator {
  display: none !important;
}

/* 1. [!branch] — Right-angle Tree (Horizontal multi-level cascading) */
.callout[data-callout="branch"] > .callout-title {
  margin-right: 18px;
}

.callout[data-callout="branch"] > .callout-title::after {
  content: "";
  position: absolute;
  right: -19px;
  top: calc(50% - 1px);
  width: 18px;
  height: 0;
  border-top: 2px solid var(--branch-line-color);
}

.callout[data-callout="branch"] .callout-content ul {
  list-style: none !important;
  margin: 0 !important;
  padding-left: 22px !important;
  position: relative;
}

.callout[data-callout="branch"] .callout-content li {
  position: relative;
  width: fit-content;
  min-width: 110px;
  max-width: 340px;
  margin: 6px 0 !important;
  padding: 6px 12px !important;
  background-color: var(--background-primary-alt);
  border: 1px solid var(--branch-border);
  border-radius: 6px;
  line-height: 1.55;
}

.callout[data-callout="branch"] .callout-content li::marker {
  display: none;
  content: "";
}

.callout[data-callout="branch"] .callout-content li::before {
  content: "";
  box-sizing: border-box;
  position: absolute;
  left: -22px;
  top: calc(50% - 1px);
  width: 22px;
  height: 0;
  border-top: 2px solid var(--branch-line-color);
}

.callout[data-callout="branch"] .callout-content li::after {
  content: "";
  box-sizing: border-box;
  position: absolute;
  left: -22px;
  top: -4px;
  bottom: -4px;
  width: 0;
  border-left: 2px solid var(--branch-line-color);
}

.callout[data-callout="branch"] .callout-content li:first-child::after {
  top: calc(50% - 1px);
}

.callout[data-callout="branch"] .callout-content li:last-child::after {
  bottom: calc(50% - 1px);
}

.callout[data-callout="branch"] .callout-content li:only-child::after {
  display: none;
}

/* Horizontal multi-level node for [!branch] */
.callout[data-callout="branch"] .callout-content li.has-branch-children {
  display: flex;
  flex-direction: row;
  align-items: center;
  width: auto;
  min-width: 0;
  max-width: none;
  padding: 0 !important;
  background: transparent !important;
  border: none !important;
}

.callout[data-callout="branch"] .callout-content li.has-branch-children > .branch-node-label {
  flex: 0 0 auto;
  position: relative;
  margin-right: 18px;
  width: fit-content;
  max-width: 240px;
  padding: 6px 12px;
  background-color: var(--background-primary-alt);
  border: 1px solid var(--branch-border);
  border-radius: 6px;
  line-height: 1.55;
}

.callout[data-callout="branch"] .callout-content li.has-branch-children > .branch-node-label::after {
  content: "";
  position: absolute;
  right: -19px;
  top: calc(50% - 1px);
  width: 18px;
  height: 0;
  border-top: 2px solid var(--branch-line-color);
}

.callout[data-callout="branch"] .callout-content li.has-branch-children > ul {
  flex: 0 0 auto;
  margin-top: 0 !important;
  padding-left: 22px !important;
}

/* 2. [!mind] — Rounded Corner Curve Tree (XMind style, Horizontal multi-level) */
.callout[data-callout="mind"] > .callout-title {
  margin-right: 18px;
}

.callout[data-callout="mind"] > .callout-title::after {
  content: "";
  position: absolute;
  right: -19px;
  top: calc(50% - 1px);
  width: 18px;
  height: 0;
  border-top: 2px solid var(--branch-line-color);
}

.callout[data-callout="mind"] .callout-content ul {
  list-style: none !important;
  margin: 0 !important;
  padding-left: 24px !important;
  position: relative;
}

.callout[data-callout="mind"] .callout-content li {
  position: relative;
  width: fit-content;
  min-width: 110px;
  max-width: 340px;
  margin: 6px 0 !important;
  padding: 6px 12px !important;
  background-color: var(--background-primary-alt);
  border: 1px solid var(--branch-border);
  border-radius: 8px;
  line-height: 1.55;
}

.callout[data-callout="mind"] .callout-content li::marker {
  display: none;
  content: "";
}

.callout[data-callout="mind"] .callout-content li::before {
  content: "";
  box-sizing: border-box;
  position: absolute;
  left: -24px;
  top: calc(50% - 1px);
  width: 24px;
  height: 0;
  background: transparent;
  border-top: 2px solid var(--branch-line-color);
}

.callout[data-callout="mind"] .callout-content li::after {
  content: "";
  box-sizing: border-box;
  position: absolute;
  left: -24px;
  top: -4px;
  bottom: -4px;
  width: 0;
  background: transparent;
  border-left: 2px solid var(--branch-line-color);
}

.callout[data-callout="mind"] .callout-content li:first-child::before {
  top: calc(50% - 1px);
  bottom: -4px;
  height: auto;
  background: transparent;
  border-top: 2px solid var(--branch-line-color);
  border-left: 2px solid var(--branch-line-color);
  border-top-left-radius: 12px;
}

.callout[data-callout="mind"] .callout-content li:first-child::after {
  display: none;
}

.callout[data-callout="mind"] .callout-content li:last-child::before {
  top: -4px;
  bottom: calc(50% - 1px);
  height: auto;
  background: transparent;
  border-bottom: 2px solid var(--branch-line-color);
  border-left: 2px solid var(--branch-line-color);
  border-top: none;
  border-bottom-left-radius: 12px;
}

.callout[data-callout="mind"] .callout-content li:last-child::after {
  display: none;
}

.callout[data-callout="mind"] .callout-content li:only-child::before {
  top: calc(50% - 1px);
  bottom: auto;
  height: 0;
  border: none;
  border-top: 2px solid var(--branch-line-color);
  border-radius: 0;
  background: transparent;
}

/* Horizontal multi-level node for [!mind] */
.callout[data-callout="mind"] .callout-content li.has-branch-children {
  display: flex;
  flex-direction: row;
  align-items: center;
  width: auto;
  min-width: 0;
  max-width: none;
  padding: 0 !important;
  background: transparent !important;
  border: none !important;
}

.callout[data-callout="mind"] .callout-content li.has-branch-children > .branch-node-label {
  flex: 0 0 auto;
  position: relative;
  margin-right: 18px;
  width: fit-content;
  max-width: 240px;
  padding: 6px 12px;
  background-color: var(--background-primary-alt);
  border: 1px solid var(--branch-border);
  border-radius: 8px;
  line-height: 1.55;
}

.callout[data-callout="mind"] .callout-content li.has-branch-children > .branch-node-label::after {
  content: "";
  position: absolute;
  right: -19px;
  top: calc(50% - 1px);
  width: 18px;
  height: 0;
  border-top: 2px solid var(--branch-line-color);
}

.callout[data-callout="mind"] .callout-content li.has-branch-children > ul {
  flex: 0 0 auto;
  margin-top: 0 !important;
  padding-left: 24px !important;
}

/* 3. [!fork] — Radial "<" Fork Lines (Auto-adapts 2/3/4/5 branches via :has()) */
.callout[data-callout="fork"] > .callout-content > ul {
  padding-left: 44px !important;
  background-repeat: no-repeat;
  background-position: left center;
  background-size: 40px 100%;
}

.callout[data-callout="fork"] > .callout-content > ul > li {
  position: relative;
  margin: 8px 0 !important;
  padding: 7px 12px !important;
  background-color: var(--background-primary-alt);
  border: 1px solid var(--branch-border);
  border-radius: 6px;
  line-height: 1.55;
}

.callout[data-callout="fork"] > .callout-content > ul > li::marker {
  display: none;
  content: "";
}

.callout[data-callout="fork"] > .callout-content > ul:has(> li:only-child) {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 100' preserveAspectRatio='none'%3E%3Cpath d='M0 50 L40 50' stroke='%23888888' stroke-width='2' vector-effect='non-scaling-stroke' fill='none'/%3E%3C/svg%3E");
}

.callout[data-callout="fork"] > .callout-content > ul:has(> li:nth-child(2):last-child) {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 100' preserveAspectRatio='none'%3E%3Cpath d='M0 50 L40 24 M0 50 L40 76' stroke='%23888888' stroke-width='2' stroke-linecap='round' vector-effect='non-scaling-stroke' fill='none'/%3E%3C/svg%3E");
}

.callout[data-callout="fork"] > .callout-content > ul:has(> li:nth-child(3):last-child) {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 100' preserveAspectRatio='none'%3E%3Cpath d='M0 50 L40 16 M0 50 L40 50 M0 50 L40 84' stroke='%23888888' stroke-width='2' stroke-linecap='round' vector-effect='non-scaling-stroke' fill='none'/%3E%3C/svg%3E");
}

.callout[data-callout="fork"] > .callout-content > ul:has(> li:nth-child(4):last-child) {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 100' preserveAspectRatio='none'%3E%3Cpath d='M0 50 L40 12 M0 50 L40 37 M0 50 L40 63 M0 50 L40 88' stroke='%23888888' stroke-width='2' stroke-linecap='round' vector-effect='non-scaling-stroke' fill='none'/%3E%3C/svg%3E");
}

.callout[data-callout="fork"] > .callout-content > ul:has(> li:nth-child(5):last-child) {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 100' preserveAspectRatio='none'%3E%3Cpath d='M0 50 L40 10 M0 50 L40 30 M0 50 L40 50 M0 50 L40 70 M0 50 L40 90' stroke='%23888888' stroke-width='2' stroke-linecap='round' vector-effect='non-scaling-stroke' fill='none'/%3E%3C/svg%3E");
}

.callout[data-callout="fork"] > .callout-content > ul:has(> li:nth-child(6)) {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 100' preserveAspectRatio='none'%3E%3Cpath d='M0 50 L18 50 M18 6 L18 94 M18 6 L40 6 M18 94 L40 94' stroke='%23888888' stroke-width='2' stroke-linecap='round' vector-effect='non-scaling-stroke' fill='none'/%3E%3C/svg%3E");
}

/* 4. [!brace] — Auto-Stretching Curly Brace "{" */
.callout[data-callout="brace"] > .callout-content > ul {
  padding-left: 34px !important;
  background-repeat: no-repeat;
  background-position: left center;
  background-size: 26px 100%;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 26 100' preserveAspectRatio='none'%3E%3Cpath d='M24 3 C14 3 14 8 14 16 L14 40 C14 47 9 50 2 50 C9 50 14 53 14 60 L14 84 C14 92 14 97 24 97' stroke='%23888888' stroke-width='2.2' stroke-linecap='round' vector-effect='non-scaling-stroke' fill='none'/%3E%3C/svg%3E");
}

.callout[data-callout="brace"] > .callout-content > ul > li {
  margin: 6px 0 !important;
  padding: 6px 12px !important;
  background-color: var(--background-primary-alt);
  border: 1px solid var(--branch-border);
  border-radius: 6px;
  line-height: 1.55;
}

.callout[data-callout="brace"] > .callout-content > ul > li::marker {
  display: none;
  content: "";
}

/* 5. [!compare] — Auto-Column Side-by-Side Comparison Cards */
.callout[data-callout="compare"] {
  padding: 10px 12px;
  margin: 1em 0;
  background-color: var(--background-secondary);
  border: 1px solid var(--background-modifier-border);
  border-radius: 8px;
}

.callout[data-callout="compare"] > .callout-title {
  margin-bottom: 10px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--background-modifier-border);
  font-weight: 600;
  color: var(--text-normal);
}

.callout[data-callout="compare"] > .callout-title > .callout-icon {
  display: none;
}

.callout[data-callout="compare"] > .callout-title:has(> .callout-title-inner:empty) {
  display: none;
}

.callout[data-callout="compare"] > .callout-content {
  padding: 0;
  margin: 0;
}

.callout[data-callout="compare"] > .callout-content > ul {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 10px;
  list-style: none !important;
  margin: 0 !important;
  padding: 0 !important;
}

.callout[data-callout="compare"] > .callout-content > ul > li {
  margin: 0 !important;
  padding: 10px 12px !important;
  background-color: var(--background-primary);
  border: 1px solid var(--background-modifier-border);
  border-radius: 6px;
  line-height: 1.55;
}

.callout[data-callout="compare"] > .callout-content > ul > li::marker {
  display: none;
  content: "";
}

/* ===== Status Bar Live Height Popover ===== */
#cMenuModalBar.cMenu-dragging-bottom {
  transition: none !important;
}

#cMenuStatusPopover {
  position: fixed;
  z-index: var(--layer-popover, 100);
  width: 236px;
  padding: 10px 12px;
  border-radius: 8px;
  background-color: var(--background-primary);
  border: 1px solid var(--background-modifier-border);
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.22);
  display: flex;
  flex-direction: column;
  gap: 10px;
  user-select: none;
  font-size: 13px;
  color: var(--text-normal);
}

#cMenuStatusPopover .cMenuPopRow {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

#cMenuStatusPopover .cMenuPopSliderBlock {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

#cMenuStatusPopover .cMenuPopValue {
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  color: var(--text-muted);
  background: var(--background-secondary);
  padding: 1px 6px;
  border-radius: 4px;
}

#cMenuStatusPopover .cMenuPopSlider {
  width: 100%;
  margin: 0;
  cursor: ew-resize;
  background: linear-gradient(
    to right,
    var(--interactive-accent) 0%,
    var(--interactive-accent) var(--cmenu-pct, 0%),
    var(--background-modifier-border) var(--cmenu-pct, 0%),
    var(--background-modifier-border) 100%
  ) !important;
  background-size: 100% 100% !important;
}

#cMenuStatusPopover .cMenuPopActions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  padding-top: 6px;
  border-top: 1px solid var(--background-modifier-border);
}

#cMenuStatusPopover .cMenuPopActions button {
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  height: 28px;
  padding: 0 6px;
  margin: 0;
  cursor: pointer;
}

/* ===== Custom Glyph Button & Unified Symbol/Template Modal ===== */
.cMenuGlyphText {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 600;
  line-height: 1;
  min-width: 18px;
  min-height: 18px;
  color: currentColor;
  font-family: var(--font-text), "Segoe UI Symbol", "Cambria Math", sans-serif;
}

.cMenuGlyphText.is-compact {
  font-size: 12px;
  letter-spacing: -0.02em;
}

.cMenuModeSeg {
  display: inline-flex;
  border: 1px solid var(--background-modifier-border);
  border-radius: 6px;
  overflow: hidden;
  background: var(--background-secondary);
}

.cMenuModeSegBtn {
  margin: 0 !important;
  padding: 5px 10px !important;
  height: auto !important;
  font-size: 12px !important;
  line-height: 1.3 !important;
  border: none !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  background: transparent !important;
  color: var(--text-normal) !important;
  cursor: pointer;
}

.cMenuModeSegBtn + .cMenuModeSegBtn {
  border-left: 1px solid var(--background-modifier-border) !important;
}

.cMenuModeSegBtn.is-active {
  background: var(--interactive-accent) !important;
  color: var(--text-on-accent) !important;
  font-weight: 600;
}

.cMenuSubEditorBox {
  margin: 8px 0 12px;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid var(--interactive-accent);
  background: var(--background-secondary);
}

.cMenuSubEditorTitle {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 6px;
  color: var(--text-normal);
}

.cMenuSubItemGlyphPreview {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 4px;
  background: var(--background-modifier-hover);
}

.cMenuSubItemMeta {
  font-size: 12px;
  color: var(--text-muted);
}

.cMenuRootHintBanner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
  margin: 4px 0 10px;
  padding: 8px 12px;
  border-radius: 6px;
  border: 1px solid var(--background-modifier-border);
  background: var(--background-secondary);
  font-size: 12px;
  color: var(--text-normal);
}

.cMenuRootHintMeta {
  color: var(--text-muted);
}

.cMenuTemplateSelect {
  max-width: 260px;
}

.cMenuNewDocPathPreview {
  margin-top: 4px;
  font-size: 11px;
  color: var(--text-accent);
  font-family: var(--font-monospace);
}

.cMenuInlineCreateBox {
  margin: 0 0 12px;
  padding: 8px 12px;
  border-radius: 6px;
  border: 1px dashed var(--interactive-accent);
  background: var(--background-secondary);
}

.cMenuInlineRows {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin: 6px 0 12px;
}

.cMenuInlineRowHeader {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 0 4px;
  font-size: 11px;
  color: var(--text-muted);
}

.cMenuInlineRow {
  display: flex;
  align-items: center;
  gap: 6px;
}

.cMenuInlineRow .cMenuColGrip,
.cMenuInlineRowHeader .cMenuColGrip {
  width: 18px;
  flex: 0 0 18px;
}

.cMenuInlineDragHandle {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 24px;
  flex: 0 0 18px;
  color: var(--text-faint);
  cursor: grab;
}

.cMenuInlineDragHandle:hover {
  color: var(--text-normal);
}

.cMenuInlineRow.is-dragging,
.cMenuInlineSlotCard.is-dragging {
  opacity: 0.45;
}

.cMenuInlineRow.cMenu-drop-before,
.cMenuInlineSlotCard.cMenu-drop-before {
  box-shadow: inset 0 2px 0 0 var(--interactive-accent);
}

.cMenuInlineRow.cMenu-drop-after,
.cMenuInlineSlotCard.cMenu-drop-after {
  box-shadow: inset 0 -2px 0 0 var(--interactive-accent);
}

.cMenuInlineRow .cMenuColGlyph,
.cMenuInlineRowHeader .cMenuColGlyph {
  width: 68px;
  flex: 0 0 68px;
  text-align: center;
}

.cMenuInlineRow .cMenuColContent,
.cMenuInlineRowHeader .cMenuColContent {
  flex: 1.4 1 0;
  min-width: 110px;
}

.cMenuInlineRow .cMenuColName,
.cMenuInlineRowHeader .cMenuColName {
  flex: 1 1 0;
  min-width: 80px;
}

.cMenuInlineRow .cMenuColSelect {
  flex: 1 1 0;
  min-width: 150px;
}

.cMenuInlineRow .cMenuColAct,
.cMenuInlineRowHeader .cMenuColAct {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 3px;
  flex: 0 0 auto;
}

.cMenuInlineRow .cMenuColAct button {
  padding: 2px 6px !important;
  font-size: 11px !important;
  height: 26px !important;
  min-width: 24px !important;
}

.cMenuInlineSlotCard {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 8px;
  border-radius: 6px;
  border: 1px solid var(--background-modifier-border);
  background: var(--background-secondary);
}

.cMenuInlineSlotCreate {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding-top: 4px;
  border-top: 1px dashed var(--background-modifier-border);
}

.cMenuInlineSlotCreate input,
.cMenuInlineSlotCreate textarea {
  width: 100%;
  font-size: 12px;
}

.cMenuFolderPreviewBox {
  margin: 4px 0 10px;
  padding: 8px 12px;
  border-radius: 6px;
  border: 1px solid var(--background-modifier-border);
  background: var(--background-secondary);
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.45;
}

.cMenuFolderPreviewBox.is-warn {
  border-color: var(--text-warning);
  color: var(--text-warning);
}

#cMenuModalBar .cMenuHoverSubbar .cMenuFolderSubBtn {
  width: auto !important;
  min-width: 30px;
  max-width: 150px;
  padding: 0 8px !important;
  font-size: 12px !important;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Multi-select merge toolbar & expandable sub-items */
.cMenuMultiToggleBtn.is-active {
  background: var(--interactive-accent) !important;
  color: var(--text-on-accent) !important;
}

.cMenuMultiBar {
  position: sticky;
  top: 0;
  z-index: 8;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  margin: 8px 0 10px;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid var(--interactive-accent);
  background: var(--background-secondary);
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.14);
}

.cMenuMultiBarInfo {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  font-size: 13px;
  color: var(--text-normal);
  font-weight: 500;
}

.cMenuMultiBarTag {
  display: inline-block;
  padding: 1px 7px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  background: var(--background-modifier-hover);
  color: var(--text-accent);
}

.cMenuMultiBarHint {
  font-size: 12px;
  color: var(--text-muted);
  font-weight: 400;
}

.cMenuMultiBarActions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}

.cMenuMultiBarActions button {
  font-size: 12px !important;
  padding: 4px 10px !important;
  height: 28px !important;
}

.cMenuMultiBarActions button.cMenuDangerBtn:not(:disabled) {
  color: var(--text-error);
  border-color: var(--text-error);
}

.cMenuMultiCheckbox {
  width: 16px;
  height: 16px;
  margin: 0 6px 0 2px;
  flex: 0 0 auto;
  cursor: pointer;
  accent-color: var(--interactive-accent);
}

.cMenuMultiCheckbox:disabled {
  cursor: not-allowed;
  opacity: 0.45;
}

.cMenuExpandBtn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px !important;
  height: 22px !important;
  min-width: 22px !important;
  padding: 0 !important;
  margin-right: 4px;
  border-radius: 4px;
  font-size: 11px !important;
  color: var(--text-muted);
  background: transparent !important;
  box-shadow: none !important;
  cursor: pointer;
}

.cMenuExpandBtn:hover {
  background: var(--background-modifier-hover) !important;
  color: var(--text-normal);
}

.cMenuCommandItem.is-multi-mode {
  cursor: pointer;
  transition: background-color 0.12s ease, border-color 0.12s ease, opacity 0.12s ease;
}

.cMenuCommandItem.is-multi-selected {
  border-color: var(--interactive-accent) !important;
  background: var(--background-secondary-alt, var(--background-secondary)) !important;
}

.cMenuCommandItem.is-merge-disabled {
  opacity: 0.46;
  cursor: not-allowed;
}

.cMenuSubPickerList {
  margin: -4px 0 8px 30px;
  padding: 6px 10px;
  border-left: 2px solid var(--interactive-accent);
  border-radius: 0 6px 6px 0;
  background: var(--background-secondary);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.cMenuSubPickerRow {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 8px;
  border-radius: 5px;
  cursor: pointer;
  transition: background-color 0.1s ease;
}

.cMenuSubPickerRow:hover {
  background: var(--background-modifier-hover);
}

.cMenuSubPickerRow.is-selected {
  background: var(--background-modifier-active-hover, var(--background-modifier-hover));
}

.cMenuSubPickerRow.is-disabled {
  opacity: 0.48;
  cursor: not-allowed;
}

.cMenuSubPickerRow .cMenuRowIconPreview {
  width: 24px;
  height: 24px;
  min-width: 24px;
  margin-right: 0;
}

.cMenuSubPickerName {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-normal);
}

.cMenuSubPickerMeta {
  font-size: 11px;
  color: var(--text-muted);
  margin-left: auto;
  max-width: 240px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.cMenuDissolveBtn {
  color: var(--text-warning) !important;
}

/* Deleted History Modal */
.cMenuHistoryModal {
  max-width: 660px;
}

.cMenuHistoryHeader {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 4px;
}

.cMenuHistoryHeader h2 {
  margin: 0;
}

.cMenuHistoryClearBtn.is-danger {
  background: var(--text-error) !important;
  color: #fff !important;
}

.cMenuHistoryHint {
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 10px;
  line-height: 1.45;
}

.cMenuHistoryToolbar {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 10px;
}

.cMenuHistorySearch {
  width: 100%;
  font-size: 13px;
}

.cMenuHistoryFilterSeg {
  align-self: flex-start;
}

.cMenuHistoryList {
  max-height: 52vh;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding-right: 2px;
}

.cMenuHistoryEmpty {
  padding: 26px 12px;
  text-align: center;
  font-size: 13px;
  color: var(--text-muted);
  border: 1px dashed var(--background-modifier-border);
  border-radius: 8px;
}

.cMenuHistoryRow {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 7px;
  border: 1px solid var(--background-modifier-border);
  background: var(--background-secondary);
}

.cMenuHistoryInfo {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.cMenuHistoryTitle {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  font-size: 13px;
}

.cMenuHistoryBadge {
  font-size: 11px;
  color: var(--text-accent);
  font-weight: 600;
}

.cMenuHistoryName {
  font-weight: 600;
  color: var(--text-normal);
}

.cMenuHistoryFromGroup {
  font-size: 11px;
  padding: 0 6px;
  border-radius: 999px;
  background: var(--background-modifier-hover);
  color: var(--text-muted);
}

.cMenuHistoryMeta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11.5px;
  color: var(--text-muted);
}

.cMenuHistorySummary {
  flex: 1 1 auto;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.cMenuHistoryTime {
  flex: 0 0 auto;
  opacity: 0.85;
}

.cMenuHistoryWarn {
  font-size: 11.5px;
  color: var(--text-warning);
}

.cMenuHistoryDupHint {
  font-size: 11.5px;
  color: var(--text-accent);
}

.cMenuHistoryAct {
  flex: 0 0 auto;
}

.cMenuHistoryRestoreBtn {
  font-size: 12px !important;
  padding: 4px 12px !important;
  height: 28px !important;
}

.cMenuUndoNoticeWrap {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.cMenuNoticeUndoBtn {
  padding: 2px 8px !important;
  font-size: 12px !important;
  height: 24px !important;
  border-radius: 4px;
  cursor: pointer;
}
"""

GROUPS_ENGINE_JS = r"""
/* ===== cMenu Local Groups, Wavy, Branch Engine & Highlight Color ===== */
const CMENU_WAVY_ICON_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M3.5 3.5 L7.5 15.5 L12 7.2 L16.5 15.5 L20.5 3.5"/><path fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" d="M3 19.8 Q5.25 17.6 7.5 19.8 T12 19.8 T16.5 19.8 T21 19.8"/></svg>`;
const CMENU_BRANCH_MIND_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M3 12 H9 M19 5 H13 A4 4 0 0 0 9 9 V15 A4 4 0 0 0 13 19 H19 M9 12 H19"/></svg>`;
const CMENU_BRANCH_TREE_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M3 12 H9 M19 5 H9 V19 H19 M9 12 H19"/></svg>`;
const CMENU_BRANCH_FORK_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M19.5 4.5 L4.5 12 L19.5 19.5 M4.5 12 H19.5"/></svg>`;
const CMENU_BRANCH_BRACE_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M10 4 C7.5 4 7.5 6 7.5 8.5 C7.5 10.5 6 12 4 12 C6 12 7.5 13.5 7.5 15.5 C7.5 18 7.5 20 10 20 M13.5 7 H20 M13.5 12 H20 M13.5 17 H20"/></svg>`;
const CMENU_BRANCH_COMPARE_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" x="3" y="4" width="18" height="16" rx="2"/><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M9 4 V20 M15 4 V20"/></svg>`;
const CMENU_CORNER_L_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M8 7 V16.5 H17"/></svg>`;

function registerCustomLocalIcons() {
    obsidian.addIcon("wavy-glyph", CMENU_WAVY_ICON_SVG);
    obsidian.addIcon("branch-mind-glyph", CMENU_BRANCH_MIND_SVG);
    obsidian.addIcon("branch-tree-glyph", CMENU_BRANCH_TREE_SVG);
    obsidian.addIcon("branch-fork-glyph", CMENU_BRANCH_FORK_SVG);
    obsidian.addIcon("branch-brace-glyph", CMENU_BRANCH_BRACE_SVG);
    obsidian.addIcon("branch-compare-glyph", CMENU_BRANCH_COMPARE_SVG);
    obsidian.addIcon("corner-glyph", CMENU_CORNER_L_SVG);
}

const BRANCH_TEMPLATE_SPECS = [
    {
        id: "insert-branch-mind",
        name: "圆角曲线分支",
        icon: "branch-mind-glyph",
        filePath: "模板/分支与对比/1-圆角曲线分支.md",
        fallback: "> [!mind] {{selection}}\n> - **情况一**：\n> - **情况二**：\n> - **情况三**：\n",
    },
    {
        id: "insert-branch-tree",
        name: "直角折线分支",
        icon: "branch-tree-glyph",
        filePath: "模板/分支与对比/2-直角折线分支.md",
        fallback: "> [!branch] {{selection}}\n> - **情况一**：\n> - **情况二**：\n> - **情况三**：\n",
    },
    {
        id: "insert-branch-fork",
        name: "尖角射线分叉",
        icon: "branch-fork-glyph",
        filePath: "模板/分支与对比/3-尖角射线分叉.md",
        fallback: "> [!fork] {{selection}}\n> - **情况一**：\n> - **情况二**：\n",
    },
    {
        id: "insert-branch-brace",
        name: "大括号分支",
        icon: "branch-brace-glyph",
        filePath: "模板/分支与对比/4-大括号分支.md",
        fallback: "> [!brace] {{selection}}\n> - **情况一**：\n> - **情况二**：\n> - **情况三**：\n",
    },
    {
        id: "insert-branch-compare",
        name: "多列并排对比",
        icon: "branch-compare-glyph",
        filePath: "模板/分支与对比/5-多列并排对比.md",
        fallback: "> [!compare] {{selection}}\n> - **方案 A**：\n> - **方案 B**：\n> - **方案 C**：\n",
    },
];

function insertTemplateRawText(app, rawTemplate) {
    const view = app.workspace.getActiveViewOfType(obsidian.MarkdownView);
    if (!view || !view.editor) {
        new obsidian.Notice("请先打开一个 Markdown 笔记再插入模板");
        return;
    }
    const editor = view.editor;
    const now = new Date();
    const noteTitle = view.file ? view.file.basename : "";
    let raw = String(rawTemplate || "")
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

function registerBranchCommands(plugin) {
    BRANCH_TEMPLATE_SPECS.forEach((spec) => {
        plugin.addCommand({
            id: spec.id,
            name: spec.name,
            icon: spec.icon,
            callback: () => __awaiter(plugin, void 0, void 0, function* () {
                const file = this.app.vault.getAbstractFileByPath(spec.filePath);
                if (file && file instanceof obsidian.TFile) {
                    yield insertTemplateFile(this.app, file);
                } else {
                    insertTemplateRawText(this.app, spec.fallback);
                }
            }),
        });
    });
}

function wrapBranchListItem(li) {
    if (!li || li.classList.contains("has-branch-children")) return;
    const childUl = Array.from(li.children).find((ch) => ch.tagName === "UL");
    if (!childUl) return;

    const labelDiv = document.createElement("div");
    labelDiv.className = "branch-node-label";

    const nodesToMove = [];
    for (let node = li.firstChild; node && node !== childUl; node = node.nextSibling) {
        if (
            node.nodeType === 1 &&
            (node.classList.contains("list-bullet") || node.classList.contains("list-collapse-indicator"))
        ) {
            continue;
        }
        nodesToMove.push(node);
    }
    if (nodesToMove.length === 0) return;

    nodesToMove.forEach((n) => labelDiv.appendChild(n));
    li.insertBefore(labelDiv, childUl);
    li.classList.add("has-branch-children");
}

function registerBranchHorizontalProcessor(plugin) {
    plugin.registerMarkdownPostProcessor((el) => {
        const selector = '.callout[data-callout="mind"] li, .callout[data-callout="branch"] li';
        el.querySelectorAll(selector).forEach(wrapBranchListItem);
        if (el.closest && el.closest('.callout[data-callout="mind"], .callout[data-callout="branch"]')) {
            if (el.tagName === "LI") {
                wrapBranchListItem(el);
            } else {
                el.querySelectorAll("li").forEach(wrapBranchListItem);
            }
        }
    });
}

function refreshCMenuKeepingScroll(settingTab) {
    const scrollHost = settingTab && settingTab.containerEl
        ? (settingTab.containerEl.closest(".vertical-tab-content") || settingTab.containerEl)
        : null;
    const prevTop = scrollHost ? scrollHost.scrollTop : 0;
    selfDestruct();
    cMenuPopover(settingTab.app, settingTab.plugin.settings);
    settingTab.display();
    if (scrollHost) {
        requestAnimationFrame(() => {
            scrollHost.scrollTop = prevTop;
        });
    }
}

function refreshSettingsOnlyKeepingScroll(settingTab) {
    const scrollHost = settingTab && settingTab.containerEl
        ? (settingTab.containerEl.closest(".vertical-tab-content") || settingTab.containerEl)
        : null;
    const prevTop = scrollHost ? scrollHost.scrollTop : 0;
    settingTab.display();
    if (scrollHost) {
        requestAnimationFrame(() => {
            scrollHost.scrollTop = prevTop;
        });
    }
}

function applyHighlightColorStyle(color) {
    const styleId = "cmenu-local-highlight-style";
    let el = document.getElementById(styleId);
    const val = (color || "").trim();
    if (!val) {
        if (el) el.remove();
        return;
    }
    if (!el) {
        el = document.createElement("style");
        el.id = styleId;
        document.head.appendChild(el);
    }
    el.textContent = `
.markdown-rendered mark,
.markdown-preview-view mark,
.cm-s-obsidian span.cm-highlight {
  background-color: ${val} !important;
}
`;
}

function attachHoverSubbar(app, cMenu, item) {
    const bMode = item.type === "template-branch" ? getBranchMode(item) : null;
    const isSnippetGroup = item.type === "template-branch" && bMode === "group";
    const isFolderGroup = item.type === "template-branch" && bMode === "folder";
    const wrap = cMenu.createDiv({ cls: "cMenuGroupWrap" });
    const mainBtn = new obsidian.ButtonComponent(wrap);
    mainBtn
        .setClass("cMenuCommandItem")
        .setTooltip(item.name || (isFolderGroup ? "模板目录" : isSnippetGroup ? "符号分组" : "命令分组"));
    applyButtonDisplay(mainBtn.buttonEl, item.icon, isFolderGroup ? "git-branch" : isSnippetGroup ? "sparkles" : "layers");
    mainBtn.buttonEl.addClass("cMenuGroupBtn");
    mainBtn.buttonEl.addEventListener("mousedown", (e) => e.preventDefault());

    const subbar = wrap.createDiv({ cls: "cMenuHoverSubbar" });

    const renderFolderSubbar = () => {
        subbar.empty();
        const folderPath = normalizeVaultPath(item.folderPath || "");
        const folder = folderPath
            ? app.vault.getAbstractFileByPath(folderPath)
            : app.vault.getRoot();
        if (!folder || !(folder instanceof obsidian.TFolder)) {
            const emptyBtn = new obsidian.ButtonComponent(subbar);
            emptyBtn.setButtonText(`未找到: ${folderPath || "/"}`).setDisabled(true);
            return;
        }
        const children = (folder.children || []).slice().sort((a, b) => {
            const aIsDir = a instanceof obsidian.TFolder;
            const bIsDir = b instanceof obsidian.TFolder;
            if (aIsDir !== bIsDir) return aIsDir ? 1 : -1;
            return a.name.localeCompare(b.name, "zh-Hans-CN", { numeric: true });
        });
        const validChildren = children.filter(
            (c) => (c instanceof obsidian.TFolder) || (c instanceof obsidian.TFile && c.extension === "md")
        );
        if (validChildren.length === 0) {
            const emptyBtn = new obsidian.ButtonComponent(subbar);
            emptyBtn.setButtonText("空文件夹").setDisabled(true);
            return;
        }
        const limit = Number(item.maxItems) > 0 ? Number(item.maxItems) : validChildren.length;
        const directItems = validChildren.slice(0, limit);
        const overflowItems = validChildren.slice(limit);

        directItems.forEach((child) => {
            const sb = new obsidian.ButtonComponent(subbar);
            sb.setClass("cMenuCommandItem");
            sb.buttonEl.addClass("cMenuFolderSubBtn");
            sb.buttonEl.addEventListener("mousedown", (e) => e.preventDefault());
            if (child instanceof obsidian.TFolder) {
                sb.setButtonText(`📁 ${child.name} ▸`)
                    .setTooltip(`子文件夹：${child.path}`);
                sb.onClick((evt) => {
                    const subMenu = new obsidian.Menu();
                    populateFolderMenu(app, subMenu, child, item.maxItems || 0);
                    const rect = sb.buttonEl.getBoundingClientRect();
                    subMenu.showAtPosition({ x: rect.left, y: Math.max(8, rect.top - 6) });
                });
            } else {
                sb.setButtonText(child.basename)
                    .setTooltip(`插入模板：${child.path}`);
                sb.onClick(() => {
                    insertTemplateFile(app, child);
                    if (!wrap.hasClass("is-pinned")) {
                        subbar.removeClass("is-open");
                    }
                });
            }
        });

        if (overflowItems.length > 0) {
            const moreBtn = new obsidian.ButtonComponent(subbar);
            moreBtn.setClass("cMenuCommandItem");
            moreBtn.buttonEl.addClass("cMenuFolderSubBtn");
            moreBtn.setButtonText(`更多 (${overflowItems.length}) ▸`)
                .setTooltip("展开其余模板");
            moreBtn.buttonEl.addEventListener("mousedown", (e) => e.preventDefault());
            moreBtn.onClick(() => {
                const subMenu = new obsidian.Menu();
                overflowItems.forEach((child) => {
                    if (child instanceof obsidian.TFolder) {
                        subMenu.addItem((mi) => {
                            mi.setTitle(child.name).setIcon("folder");
                            if (typeof mi.setSubmenu === "function") {
                                populateFolderMenu(app, mi.setSubmenu(), child, item.maxItems || 0);
                            }
                        });
                    } else if (child instanceof obsidian.TFile && child.extension === "md") {
                        subMenu.addItem((mi) => {
                            mi.setTitle(child.basename)
                                .setIcon("file-text")
                                .onClick(() => insertTemplateFile(app, child));
                        });
                    }
                });
                const rect = moreBtn.buttonEl.getBoundingClientRect();
                subMenu.showAtPosition({ x: rect.left, y: Math.max(8, rect.top - 6) });
            });
        }
    };

    if (isFolderGroup) {
        renderFolderSubbar();
    } else {
        const subs = isSnippetGroup
            ? (Array.isArray(item.subItems) ? item.subItems : [])
            : (Array.isArray(item.subCommands) ? item.subCommands : []);
        if (subs.length === 0) {
            const emptyBtn = new obsidian.ButtonComponent(subbar);
            emptyBtn.setButtonText("空分组").setDisabled(true);
        } else {
            subs.forEach((sub) => {
                const sb = new obsidian.ButtonComponent(subbar);
                sb.setClass("cMenuCommandItem")
                    .setTooltip(sub.name || sub.id || "插入");
                applyButtonDisplay(sb.buttonEl, sub.icon, isSnippetGroup ? (sub.sourceType === "file" ? "file-text" : "sparkles") : "command");
                if (isSnippetGroup && !sb.buttonEl.querySelector("svg") && (sb.buttonEl.textContent || "").trim().length > 2) {
                    sb.buttonEl.addClass("cMenuFolderSubBtn");
                }
                sb.buttonEl.addEventListener("mousedown", (e) => e.preventDefault());
                sb.onClick(() => {
                    if (isSnippetGroup) {
                        executeSnippetSource(app, sub);
                    } else {
                        //@ts-ignore
                        app.commands.executeCommandById(sub.id);
                    }
                    if (!wrap.hasClass("is-pinned")) {
                        subbar.removeClass("is-open");
                    }
                });
            });
        }
    }

    let closeTimer = null;
    const openSub = () => {
        if (closeTimer) {
            clearTimeout(closeTimer);
            closeTimer = null;
        }
        if (isFolderGroup) {
            renderFolderSubbar();
        }
        cMenu.querySelectorAll(".cMenuGroupWrap").forEach((otherWrap) => {
            if (otherWrap !== wrap && !otherWrap.hasClass("is-pinned")) {
                const otherSub = otherWrap.querySelector(".cMenuHoverSubbar");
                if (otherSub) otherSub.removeClass("is-open");
            }
        });
        subbar.addClass("is-open");
    };
    const scheduleClose = () => {
        if (wrap.hasClass("is-pinned")) return;
        if (closeTimer) clearTimeout(closeTimer);
        closeTimer = setTimeout(() => {
            if (!wrap.hasClass("is-pinned")) {
                subbar.removeClass("is-open");
            }
        }, 220);
    };

    wrap.addEventListener("mouseenter", openSub);
    wrap.addEventListener("mouseleave", scheduleClose);
    subbar.addEventListener("mouseenter", openSub);
    subbar.addEventListener("mouseleave", scheduleClose);
    mainBtn.onClick(() => {
        if (closeTimer) {
            clearTimeout(closeTimer);
            closeTimer = null;
        }
        if (wrap.hasClass("is-pinned")) {
            wrap.removeClass("is-pinned");
            subbar.removeClass("is-open");
        } else {
            cMenu.querySelectorAll(".cMenuGroupWrap.is-pinned").forEach((otherWrap) => {
                if (otherWrap !== wrap) {
                    otherWrap.removeClass("is-pinned");
                    const otherSub = otherWrap.querySelector(".cMenuHoverSubbar");
                    if (otherSub) otherSub.removeClass("is-open");
                }
            });
            wrap.addClass("is-pinned");
            subbar.addClass("is-open");
        }
    });
}

const CommandGroupModal = UnifiedButtonModal;
/* ===== End cMenu Local Groups, Wavy & Highlight Color Engine ===== */
"""


def normalize_eol(s: str, eol: str) -> str:
    return s.replace("\r\n", "\n").replace("\n", eol)


def patch_styles_css(styles_path: pathlib.Path) -> str:
    raw = styles_path.read_text(encoding="utf-8")
    if CSS_MARKER in raw:
        return "already_patched"
    eol = "\r\n" if "\r\n" in raw else "\n"
    out = raw + normalize_eol("\n" + EXTRA_CSS + "\n", eol)
    with styles_path.open("w", encoding="utf-8", newline="") as f:
        f.write(out)
    return "css_patched"


def patch_main_js(main_js_path: pathlib.Path) -> str:
    raw = main_js_path.read_text(encoding="utf-8")
    if GROUPS_MARKER in raw:
        return "already_patched"

    eol = "\r\n" if "\r\n" in raw else "\n"
    content = raw.replace("\r\n", "\n")

    replacements: list[tuple[str, str, str]] = [
        # 1. Inject groups + wavy + highlight engine right after branch template engine
        (
            "inject_engine",
            "/* ===== End cMenu Local Branch Template Engine ===== */",
            "/* ===== End cMenu Local Branch Template Engine ===== */\n" + GROUPS_ENGINE_JS,
        ),
        # 2. Add highlightColor, templateRootFolder & deletedHistory to DEFAULT_SETTINGS
        (
            "default_highlight_color",
            "    cMenuNumRows: 9,\n};",
            '    cMenuNumRows: 9,\n    highlightColor: "",\n    templateRootFolder: "模板",\n    deletedHistory: [],\n};',
        ),
        # 3. Dynamic grid columns so hidden/grouped items shrink neatly
        (
            "dynamic_columns",
            """const setBottomValue = (cMenuBottomValue, cMenuNumRows) => {
    let cMenuModalBar = document.getElementById("cMenuModalBar");
    if (cMenuModalBar) {
        cMenuModalBar.setAttribute("style", `left: 50%; transform: translateX(-50%); bottom: ${cMenuBottomValue}em; grid-template-columns: ${"1fr ".repeat(cMenuNumRows)}`);
    }
};""",
            """const setBottomValue = (cMenuBottomValue, cMenuNumRows) => {
    let cMenuModalBar = document.getElementById("cMenuModalBar");
    if (cMenuModalBar) {
        const count = cMenuModalBar.children ? cMenuModalBar.children.length : cMenuNumRows;
        const cols = Math.max(1, Math.min(count || cMenuNumRows, cMenuNumRows));
        cMenuModalBar.setAttribute("style", `left: 50%; transform: translateX(-50%); bottom: ${cMenuBottomValue}em; grid-template-columns: ${"1fr ".repeat(cols)}`);
    }
};""",
        ),
        # 4. Support command-group hover subbar & mousedown focus preservation in render loop
        (
            "render_command_group",
            """            settings.menuCommands.forEach((item) => {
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
            });""",
            """            settings.menuCommands.forEach((item) => {
                if (item.enabled === false) {
                    return;
                }
                if (item.type === "command-group") {
                    attachHoverSubbar(app, cMenu, item);
                    return;
                }
                if (item.type === "template-branch") {
                    const mode = getBranchMode(item);
                    if (mode === "group" || mode === "folder") {
                        attachHoverSubbar(app, cMenu, item);
                        return;
                    }
                    var button = new obsidian.ButtonComponent(cMenu);
                    button
                        .setClass("cMenuCommandItem")
                        .setTooltip(item.name || "符号 / 模板");
                    applyButtonDisplay(button.buttonEl, item.icon, item.sourceType === "file" ? "file-text" : "sparkles");
                    button.buttonEl.addEventListener("mousedown", (e) => e.preventDefault());
                    button.buttonEl.addClass("cMenuBranchItem");
                    button.onClick(() => {
                        executeSnippetSource(app, item);
                    });
                    return;
                }
                var button = new obsidian.ButtonComponent(cMenu);
                button
                    .setClass("cMenuCommandItem")
                    .setTooltip(item.name);
                applyButtonDisplay(button.buttonEl, item.icon, "command");
                button.buttonEl.addEventListener("mousedown", (e) => e.preventDefault());
                button.onClick(() => {
                    //@ts-ignore
                    app.commands.executeCommandById(item.id);
                });
            });""",
        ),
        # 5a. Add Bottom Offset slider right after Columns slider
        (
            "settings_bottom_slider",
            """        new obsidian.Setting(containerEl)
            .setName("刷新工具栏")""",
            """        new obsidian.Setting(containerEl)
            .setName("离底部距离")
            .setDesc("调整底部工具栏距离编辑区底部的高度（单位 em，拖动实时生效）。")
            .addSlider((slider) => {
            slider
                .setLimits(0.5, 18, 0.25)
                .setValue(this.plugin.settings.cMenuBottomValue)
                .onChange(obsidian.debounce((value) => __awaiter(this, void 0, void 0, function* () {
                this.plugin.settings.cMenuBottomValue = value;
                setBottomValue(this.plugin.settings.cMenuBottomValue, this.plugin.settings.cMenuNumRows);
                yield this.plugin.saveSettings();
            }), 60, true))
                .setDynamicTooltip();
        });
        new obsidian.Setting(containerEl)
            .setName("刷新工具栏")""",
        ),
        # 5b. Add Highlight Color setting + Template Root Folder + unified "+ 添加按钮" entry
        (
            "settings_highlight_and_group_btn",
            """        new obsidian.Setting(containerEl)
            .setName("按钮与模板分支管理")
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
        });""",
            """        const hlSetting = new obsidian.Setting(containerEl)
            .setName("高亮颜色")
            .setDesc("自定义 ==高亮== 的背景色（实时全库生效，不污染 Markdown 源码）。");
        const swatchWrap = hlSetting.controlEl.createDiv({ cls: "cMenuColorSwatches" });
        const presets = [
            { name: "暖黄", hex: "#fff3a3" },
            { name: "浅粉", hex: "#ffd6e7" },
            { name: "浅蓝", hex: "#cfe8ff" },
            { name: "浅绿", hex: "#d4f7dc" },
            { name: "浅紫", hex: "#e8d8ff" },
            { name: "浅橙", hex: "#ffe0b8" },
        ];
        presets.forEach((p) => {
            const sw = swatchWrap.createEl("button", { cls: "cMenuColorSwatch" });
            sw.style.backgroundColor = p.hex;
            sw.setAttribute("aria-label", `${p.name} (${p.hex})`);
            sw.addEventListener("click", () => __awaiter(this, void 0, void 0, function* () {
                this.plugin.settings.highlightColor = p.hex;
                applyHighlightColorStyle(p.hex);
                yield this.plugin.saveSettings();
                this.display();
            }));
        });
        hlSetting.addColorPicker((cp) => {
            cp.setValue(this.plugin.settings.highlightColor || "#fff3a3")
                .onChange((val) => __awaiter(this, void 0, void 0, function* () {
                this.plugin.settings.highlightColor = val;
                applyHighlightColorStyle(val);
                yield this.plugin.saveSettings();
            }));
        });
        hlSetting.addButton((btn) => {
            btn.setButtonText("恢复默认").onClick(() => __awaiter(this, void 0, void 0, function* () {
                this.plugin.settings.highlightColor = "";
                applyHighlightColorStyle("");
                yield this.plugin.saveSettings();
                this.display();
            }));
        });

        // Global Template Root Folder Picker (for Templates)
        const curRootFolder = getTemplateRootFolder(this.plugin);
        const vaultFolders = listAllVaultFolders(this.app);
        const curRootExists = curRootFolder === "" || (this.app.vault.getAbstractFileByPath(curRootFolder) instanceof obsidian.TFolder);
        const tplFolderSetting = new obsidian.Setting(containerEl)
            .setName("模板存放文件夹")
            .setDesc("选定存放模板 .md 文档的文件夹；下方「+ 添加按钮」里选择模板 (.md) 时将自动从此文件夹扫描文档并支持新建。");

        const tplFolderSelect = tplFolderSetting.controlEl.createEl("select", { cls: "dropdown cMenuTemplateSelect" });
        const folderOptionValues = new Set();
        vaultFolders.forEach((fp) => {
            const label = fp === "" ? "/（库根目录）" : fp;
            tplFolderSelect.createEl("option", { value: fp, text: label });
            folderOptionValues.add(fp);
        });
        if (!folderOptionValues.has(curRootFolder)) {
            tplFolderSelect.createEl("option", {
                value: curRootFolder,
                text: `${curRootFolder}（尚未创建）`,
            });
            folderOptionValues.add(curRootFolder);
        }
        tplFolderSelect.createEl("option", {
            value: "__create_folder__",
            text: "➕ 新建模板文件夹...",
        });
        tplFolderSelect.value = this._creatingTemplateFolder ? "__create_folder__" : curRootFolder;
        tplFolderSelect.addEventListener("change", () => __awaiter(this, void 0, void 0, function* () {
            if (tplFolderSelect.value === "__create_folder__") {
                this._creatingTemplateFolder = true;
                this.display();
                return;
            }
            this._creatingTemplateFolder = false;
            this.plugin.settings.templateRootFolder = normalizeVaultPath(tplFolderSelect.value);
            yield this.plugin.saveSettings();
            new obsidian.Notice(`已绑定模板文件夹：${this.plugin.settings.templateRootFolder || "/ (库根目录)"}`);
            this.display();
        }));

        if (!curRootExists && !this._creatingTemplateFolder) {
            tplFolderSetting.addButton((btn) => {
                btn.setButtonText("一键创建")
                    .setCta()
                    .setTooltip(`在库中创建文件夹 ${curRootFolder}`)
                    .onClick(() => __awaiter(this, void 0, void 0, function* () {
                    try {
                        yield ensureVaultFolder(this.app, curRootFolder);
                        new obsidian.Notice(`已创建模板文件夹：${curRootFolder}`);
                        this.display();
                    } catch (e) {
                        new obsidian.Notice("创建文件夹失败：" + (e && e.message ? e.message : String(e)));
                    }
                }));
            });
        }

        if (this._creatingTemplateFolder) {
            const createBox = containerEl.createDiv({ cls: "cMenuInlineCreateBox" });
            let draftFolderPath = "";
            new obsidian.Setting(createBox)
                .setName("新建模板文件夹路径")
                .setDesc("填写库内相对路径（例如：模板 或 笔记资源/模板）")
                .addText((t) => {
                    t.setPlaceholder("例如：模板")
                        .onChange((v) => (draftFolderPath = v));
                    setTimeout(() => t.inputEl.focus(), 30);
                })
                .addButton((btn) => {
                    btn.setButtonText("创建并绑定")
                        .setCta()
                        .onClick(() => __awaiter(this, void 0, void 0, function* () {
                        const clean = normalizeVaultPath(draftFolderPath);
                        if (!clean) {
                            new obsidian.Notice("请输入文件夹名称");
                            return;
                        }
                        try {
                            yield ensureVaultFolder(this.app, clean);
                            this.plugin.settings.templateRootFolder = clean;
                            this._creatingTemplateFolder = false;
                            yield this.plugin.saveSettings();
                            new obsidian.Notice(`已创建并绑定模板文件夹：${clean}`);
                            this.display();
                        } catch (e) {
                            new obsidian.Notice("创建文件夹失败：" + (e && e.message ? e.message : String(e)));
                        }
                    }));
                })
                .addButton((btn) => {
                    btn.setButtonText("取消").onClick(() => {
                        this._creatingTemplateFolder = false;
                        this.display();
                    });
                });
        }

        new obsidian.Setting(containerEl)
            .setName("按钮管理")
            .setDesc("自由拖拽排序、开关显示/隐藏，或使用「多选合并」勾选已有同类按钮直接合并、在「回收站」找回已删除按钮。")
            .addButton((histBtn) => {
            histBtn
                .setButtonText("回收站")
                .setTooltip("查看并恢复已删除的按钮（最多保留 40 条）")
                .onClick(() => {
                new DeletedHistoryModal(this.app, this.plugin, () => {
                    refreshCMenuKeepingScroll(this);
                }).open();
            });
        })
            .addButton((multiBtn) => {
            const active = !!this._multiSelectMode;
            multiBtn
                .setButtonText(active ? "退出多选" : "多选合并")
                .setTooltip("勾选列表中的同类按钮（支持展开合并组单独勾选子项）一键合并或批量管理")
                .setClass("cMenuMultiToggleBtn");
            if (active) multiBtn.buttonEl.addClass("is-active");
            multiBtn.onClick(() => {
                this._multiSelectMode = !this._multiSelectMode;
                if (!this._multiSelectMode) {
                    if (this._selectedTopIdxSet) this._selectedTopIdxSet.clear();
                    if (this._selectedSubMap) this._selectedSubMap.clear();
                    if (this._expandedGroupIdxSet) this._expandedGroupIdxSet.clear();
                }
                refreshSettingsOnlyKeepingScroll(this);
            });
        })
            .addButton((addBtn) => {
            addBtn
                .setButtonText("+ 添加按钮")
                .setTooltip("添加按钮：单按钮 / 按钮合并 × 命令 / 符号 / 模板 (.md)")
                .setCta()
                .onClick(() => {
                new UnifiedButtonModal(this.app, this.plugin, null, (newItem) => __awaiter(this, void 0, void 0, function* () {
                    this.plugin.settings.menuCommands.push(newItem);
                    yield this.plugin.saveSettings();
                    refreshCMenuKeepingScroll(this);
                })).open();
            });
        });""",
        ),
        # 6. Replace broken SortableJS with native HTML5 drag-and-drop + grip handle + icon preview + up/down buttons
        (
            "settings_group_row",
            """        Sortable.create(cMenuCommandsContainer, {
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
                    .setTooltip("删除")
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
        });""",
            """        const cmdsList = this.plugin.settings.menuCommands;
        const totalCmds = cmdsList.length;
        const isMultiMode = !!this._multiSelectMode;
        if (!this._selectedTopIdxSet) this._selectedTopIdxSet = new Set();
        if (!this._selectedSubMap) this._selectedSubMap = new Map();
        if (!this._expandedGroupIdxSet) this._expandedGroupIdxSet = new Set();

        const clearMultiSelection = () => {
            this._selectedTopIdxSet.clear();
            this._selectedSubMap.clear();
        };
        const exitMultiMode = () => {
            this._multiSelectMode = false;
            clearMultiSelection();
            this._expandedGroupIdxSet.clear();
        };

        // Prune stale indices if list changed externally
        Array.from(this._selectedTopIdxSet).forEach((i) => {
            if (i < 0 || i >= totalCmds || isStaticMergeGroup(cmdsList[i]) || getItemMergeCategory(cmdsList[i]) === null) {
                this._selectedTopIdxSet.delete(i);
            }
        });
        Array.from(this._selectedSubMap.keys()).forEach((pIdx) => {
            if (pIdx < 0 || pIdx >= totalCmds || !isStaticMergeGroup(cmdsList[pIdx])) {
                this._selectedSubMap.delete(pIdx);
                return;
            }
            const subs = getStaticSubItems(cmdsList[pIdx]);
            const subSet = this._selectedSubMap.get(pIdx);
            Array.from(subSet).forEach((sIdx) => {
                if (sIdx < 0 || sIdx >= subs.length) subSet.delete(sIdx);
            });
            if (subSet.size === 0) this._selectedSubMap.delete(pIdx);
        });
        Array.from(this._expandedGroupIdxSet).forEach((i) => {
            if (i < 0 || i >= totalCmds || !isStaticMergeGroup(cmdsList[i])) {
                this._expandedGroupIdxSet.delete(i);
            }
        });

        // Compute current multi-select summary
        let activeCat = null;
        let selectedLeafCount = 0;
        let selectedTopSourceCount = 0;
        let hasPartialGroup = false;
        let wholeGroupSelectedCount = 0;
        let singleBtnSelectedCount = 0;

        this._selectedTopIdxSet.forEach((i) => {
            const cat = getItemMergeCategory(cmdsList[i]);
            if (!activeCat && cat) activeCat = cat;
            selectedLeafCount += 1;
            selectedTopSourceCount += 1;
            singleBtnSelectedCount += 1;
        });
        this._selectedSubMap.forEach((subSet, pIdx) => {
            if (!subSet || subSet.size === 0) return;
            const grp = cmdsList[pIdx];
            const subs = getStaticSubItems(grp);
            const cat = getItemMergeCategory(grp);
            if (!activeCat && cat) activeCat = cat;
            selectedLeafCount += subSet.size;
            selectedTopSourceCount += 1;
            if (subSet.size < subs.length) {
                hasPartialGroup = true;
            } else {
                wholeGroupSelectedCount += 1;
            }
        });

        const isOnlyOneWholeGroup = (
            selectedTopSourceCount === 1 &&
            wholeGroupSelectedCount === 1 &&
            singleBtnSelectedCount === 0 &&
            !hasPartialGroup
        );
        const canMergeNow = selectedLeafCount >= 2 && !isOnlyOneWholeGroup;
        const canBatchToggle = selectedLeafCount > 0 && !hasPartialGroup;
        const canBatchDelete = selectedLeafCount > 0;

        if (isMultiMode) {
            const bar = cMenuCommandsContainer.createDiv({ cls: "cMenuMultiBar" });
            const infoBox = bar.createDiv({ cls: "cMenuMultiBarInfo" });
            if (selectedLeafCount === 0) {
                infoBox.createSpan({
                    cls: "cMenuMultiBarHint",
                    text: "请勾选同类按钮进行合并（静态合并组可点 ▸ 展开，单独勾选子项抽离建新组）",
                });
            } else {
                infoBox.createSpan({ text: `已选 ${selectedLeafCount} 项` });
                if (activeCat) {
                    infoBox.createSpan({ cls: "cMenuMultiBarTag", text: getMergeCategoryLabel(activeCat) });
                }
                if (hasPartialGroup) {
                    infoBox.createSpan({ cls: "cMenuMultiBarHint", text: "· 含组内抽离项" });
                } else if (isOnlyOneWholeGroup) {
                    infoBox.createSpan({ cls: "cMenuMultiBarHint", text: "· 请再勾选其他同类项，或展开单独勾选部分子项" });
                }
            }

            const actBox = bar.createDiv({ cls: "cMenuMultiBarActions" });

            const mergeBtn = actBox.createEl("button", {
                text: "合并为一组",
                cls: "mod-cta",
                attr: {
                    title: canMergeNow
                        ? "打开确认弹窗微调名称、图标与顺序后正式合并"
                        : "请至少勾选 2 个同类项（或从已有组内抽离至少 2 个子项）",
                },
            });
            mergeBtn.disabled = !canMergeNow;
            mergeBtn.addEventListener("click", () => {
                if (!canMergeNow || !activeCat) return;
                const collected = [];
                const seenKeys = new Set();
                let dedupCount = 0;
                let minInsertIdx = totalCmds;
                let soleWholeGroup = null;
                let wholeGroupCount = 0;

                const pushUniqueSub = (subObj) => {
                    if (!subObj) return;
                    let key = "";
                    if (activeCat === "command") {
                        key = `cmd:${subObj.id || ""}`;
                    } else if (activeCat === "template") {
                        key = `tpl:${normalizeVaultPath(subObj.filePath || "")}`;
                    } else {
                        key = `sym:${String(subObj.content ?? "")}`;
                    }
                    if (seenKeys.has(key)) {
                        dedupCount += 1;
                        return;
                    }
                    seenKeys.add(key);
                    collected.push(cloneButtonItem(subObj));
                };

                cmdsList.forEach((item, idx) => {
                    if (!isStaticMergeGroup(item)) {
                        if (this._selectedTopIdxSet.has(idx)) {
                            if (idx < minInsertIdx) minInsertIdx = idx;
                            pushUniqueSub(singleButtonToSubItem(item));
                        }
                    } else {
                        const subSet = this._selectedSubMap.get(idx);
                        if (!subSet || subSet.size === 0) return;
                        if (idx < minInsertIdx) minInsertIdx = idx;
                        const subs = getStaticSubItems(item);
                        if (subSet.size === subs.length) {
                            wholeGroupCount += 1;
                            soleWholeGroup = item;
                        }
                        subs.forEach((s, sIdx) => {
                            if (subSet.has(sIdx)) pushUniqueSub(s);
                        });
                    }
                });

                if (collected.length < 2) {
                    new obsidian.Notice("去重后有效子项不足 2 个，无法合并");
                    return;
                }

                const useExistingGroupMeta = wholeGroupCount === 1 && soleWholeGroup && !hasPartialGroup;
                const defaultName = useExistingGroupMeta ? (soleWholeGroup.name || "") : "";
                const defaultIcon = useExistingGroupMeta
                    ? (soleWholeGroup.icon || (collected[0] && collected[0].icon) || "")
                    : ((collected[0] && collected[0].icon) || "");

                const draft = {
                    title: hasPartialGroup ? "确认抽离并合并为新组" : "确认合并按钮",
                    contentType: activeCat,
                    name: defaultName,
                    icon: defaultIcon,
                    lockMergeMode: true,
                    helperBanner: dedupCount > 0
                        ? `已汇总 ${collected.length} 个${getMergeCategoryLabel(activeCat)}项（已自动去除 ${dedupCount} 个重复项）。确认后点「保存」正式合并，点「取消」不改动原列表。`
                        : `已汇总 ${collected.length} 个${getMergeCategoryLabel(activeCat)}项。可调整组名、主图标与顺序；点「保存」正式合并，点「取消」不改动原列表。`,
                };
                if (activeCat === "command") {
                    draft.subCommands = collected;
                } else if (activeCat === "symbol") {
                    draft.mergeSymRows = collected;
                } else {
                    draft.mergeTplRows = collected;
                }

                // Snapshot selection state for safe atomic apply upon Save
                const snapTopSet = new Set(this._selectedTopIdxSet);
                const snapSubMap = new Map();
                this._selectedSubMap.forEach((v, k) => snapSubMap.set(k, new Set(v)));

                new UnifiedButtonModal(
                    this.app,
                    this.plugin,
                    null,
                    (newGroupItem) => __awaiter(this, void 0, void 0, function* () {
                        const oldList = this.plugin.settings.menuCommands;
                        const nextList = [];
                        let inserted = false;
                        const downgradedNames = [];

                        const handlePartialGroup = (oldGrp, chosenSet) => {
                            const origSubs = getStaticSubItems(oldGrp);
                            const remaining = origSubs.filter((_, sIdx) => !chosenSet.has(sIdx));
                            if (remaining.length >= 2) {
                                const updatedGrp = cloneButtonItem(oldGrp);
                                if (updatedGrp.type === "command-group") {
                                    updatedGrp.subCommands = remaining.map((s) => cloneButtonItem(s));
                                } else {
                                    updatedGrp.subItems = remaining.map((s) => cloneButtonItem(s));
                                }
                                return updatedGrp;
                            }
                            if (remaining.length === 1) {
                                const downgraded = subItemToSingleButton(oldGrp, remaining[0]);
                                if (downgraded) {
                                    downgraded.enabled = oldGrp.enabled !== false;
                                    downgradedNames.push(oldGrp.name || downgraded.name);
                                    return downgraded;
                                }
                            }
                            return null;
                        };

                        oldList.forEach((oldItem, idx) => {
                            const isStatic = isStaticMergeGroup(oldItem);
                            const isTopPicked = !isStatic && snapTopSet.has(idx);
                            const subSet = isStatic ? snapSubMap.get(idx) : null;
                            const origSubs = isStatic ? getStaticSubItems(oldItem) : [];
                            const isWholeGroupPicked = !!(isStatic && subSet && subSet.size >= origSubs.length);
                            const isPartialGroupPicked = !!(isStatic && subSet && subSet.size > 0 && subSet.size < origSubs.length);

                            if (idx === minInsertIdx && !inserted) {
                                if (isPartialGroupPicked) {
                                    const kept = handlePartialGroup(oldItem, subSet);
                                    if (kept) nextList.push(kept);
                                    nextList.push(newGroupItem);
                                    inserted = true;
                                    return;
                                }
                                nextList.push(newGroupItem);
                                inserted = true;
                                return;
                            }

                            if (isTopPicked || isWholeGroupPicked) {
                                return;
                            }
                            if (isPartialGroupPicked) {
                                const kept = handlePartialGroup(oldItem, subSet);
                                if (kept) nextList.push(kept);
                                return;
                            }
                            nextList.push(oldItem);
                        });

                        if (!inserted) {
                            nextList.push(newGroupItem);
                        }

                        this.plugin.settings.menuCommands = nextList;
                        exitMultiMode();
                        yield this.plugin.saveSettings();
                        refreshCMenuKeepingScroll(this);
                        let msg = `已合并为「${newGroupItem.name || "合并组"}」`;
                        if (downgradedNames.length > 0) {
                            msg += `（原分组「${downgradedNames.join("、")}」仅余 1 项已自动还原为单按钮）`;
                        }
                        new obsidian.Notice(msg);
                    }),
                    { prefillDraft: draft }
                ).open();
            });

            const selectedTopIdxsForVis = [];
            this._selectedTopIdxSet.forEach((i) => selectedTopIdxsForVis.push(i));
            this._selectedSubMap.forEach((subSet, pIdx) => {
                if (subSet && subSet.size > 0) selectedTopIdxsForVis.push(pIdx);
            });
            const anySelectedHidden = selectedTopIdxsForVis.some((i) => cmdsList[i] && cmdsList[i].enabled === false);
            const toggleVisLabel = !canBatchToggle
                ? "批量显隐"
                : (anySelectedHidden ? "批量显示" : "批量隐藏");

            const toggleVisBtn = actBox.createEl("button", {
                text: toggleVisLabel,
                attr: {
                    title: hasPartialGroup
                        ? "已勾选零散子项，仅整行勾选时支持批量显隐"
                        : (anySelectedHidden
                            ? "将已选按钮全部设为在底部工具栏显示"
                            : "将已选按钮全部设为在底部工具栏隐藏"),
                },
            });
            toggleVisBtn.disabled = !canBatchToggle;
            toggleVisBtn.addEventListener("click", () => __awaiter(this, void 0, void 0, function* () {
                if (!canBatchToggle) return;
                const nextEnabled = anySelectedHidden ? true : false;
                selectedTopIdxsForVis.forEach((i) => {
                    if (cmdsList[i]) cmdsList[i].enabled = nextEnabled;
                });
                yield this.plugin.saveSettings();
                refreshCMenuKeepingScroll(this);
                new obsidian.Notice(nextEnabled ? `已批量显示 ${selectedTopIdxsForVis.length} 个按钮` : `已批量隐藏 ${selectedTopIdxsForVis.length} 个按钮`);
            }));

            const batchDelBtn = actBox.createEl("button", {
                text: "批量删除",
                cls: "cMenuDangerBtn",
                attr: { title: "删除已勾选的按钮或子项（自动移入回收站并支持撤销）" },
            });
            batchDelBtn.disabled = !canBatchDelete;
            batchDelBtn.addEventListener("click", () => __awaiter(this, void 0, void 0, function* () {
                if (!canBatchDelete) return;
                const prevCommandsSnap = cloneButtonItem(this.plugin.settings.menuCommands);
                const prevHistorySnap = cloneButtonItem(this.plugin.settings.deletedHistory || []);
                const nextList = [];
                let deletedCount = 0;

                cmdsList.forEach((oldItem, idx) => {
                    const isStatic = isStaticMergeGroup(oldItem);
                    if (!isStatic) {
                        if (this._selectedTopIdxSet.has(idx)) {
                            recordDeletedToHistory(this.plugin, oldItem, idx);
                            deletedCount += 1;
                            return;
                        }
                        nextList.push(oldItem);
                        return;
                    }
                    const subSet = this._selectedSubMap.get(idx);
                    if (!subSet || subSet.size === 0) {
                        nextList.push(oldItem);
                        return;
                    }
                    const origSubs = getStaticSubItems(oldItem);
                    if (subSet.size >= origSubs.length) {
                        recordDeletedToHistory(this.plugin, oldItem, idx);
                        deletedCount += 1;
                        return;
                    }
                    const remaining = [];
                    origSubs.forEach((sub, sIdx) => {
                        if (subSet.has(sIdx)) {
                            const singleBtn = subItemToSingleButton(oldItem, sub);
                            if (singleBtn) {
                                recordDeletedToHistory(this.plugin, singleBtn, idx, { fromGroupName: oldItem.name || "合并组" });
                            }
                            deletedCount += 1;
                        } else {
                            remaining.push(sub);
                        }
                    });
                    if (remaining.length >= 2) {
                        const updatedGrp = cloneButtonItem(oldItem);
                        if (updatedGrp.type === "command-group") {
                            updatedGrp.subCommands = remaining.map((s) => cloneButtonItem(s));
                        } else {
                            updatedGrp.subItems = remaining.map((s) => cloneButtonItem(s));
                        }
                        nextList.push(updatedGrp);
                    } else if (remaining.length === 1) {
                        const downgraded = subItemToSingleButton(oldItem, remaining[0]);
                        if (downgraded) {
                            downgraded.enabled = oldItem.enabled !== false;
                            nextList.push(downgraded);
                        }
                    }
                });

                this.plugin.settings.menuCommands = nextList;
                exitMultiMode();
                yield this.plugin.saveSettings();
                refreshCMenuKeepingScroll(this);
                showUndoDeleteNotice(`已删除 ${deletedCount} 项并移入回收站`, () => __awaiter(this, void 0, void 0, function* () {
                    this.plugin.settings.menuCommands = prevCommandsSnap;
                    this.plugin.settings.deletedHistory = prevHistorySnap;
                    yield this.plugin.saveSettings();
                    refreshCMenuKeepingScroll(this);
                    new obsidian.Notice("已撤销批量删除");
                }));
            }));

            const clearSelBtn = actBox.createEl("button", { text: "清空勾选" });
            clearSelBtn.disabled = selectedLeafCount === 0;
            clearSelBtn.addEventListener("click", () => {
                clearMultiSelection();
                refreshSettingsOnlyKeepingScroll(this);
            });

            const exitBtn = actBox.createEl("button", { text: "退出" });
            exitBtn.addEventListener("click", () => {
                exitMultiMode();
                refreshSettingsOnlyKeepingScroll(this);
            });
        }

        let dragSrcIdx = -1;
        const clearDragMarkers = () => {
            cMenuCommandsContainer.querySelectorAll(".cMenuCommandItem").forEach((el) => {
                el.removeClass("is-dragging");
                el.removeClass("cMenu-drop-before");
                el.removeClass("cMenu-drop-after");
            });
        };

        cmdsList.forEach((newCommand, idx) => {
            const isBranch = newCommand.type === "template-branch";
            const isGroup = newCommand.type === "command-group";
            const bMode = isBranch ? getBranchMode(newCommand) : null;
            const isStaticGrp = isStaticMergeGroup(newCommand);
            const staticSubs = isStaticGrp ? getStaticSubItems(newCommand) : [];
            const itemCat = getItemMergeCategory(newCommand);
            const prefixLabel = `${getItemTypeBadge(newCommand)} `;

            const setting = new obsidian.Setting(cMenuCommandsContainer)
                .setClass("cMenuCommandItem")
                .setName(`${idx + 1}. ${prefixLabel}${newCommand.name}`);
            if (isBranch) {
                if (bMode === "single") {
                    const descText = newCommand.sourceType === "file"
                        ? `直插文件: ${newCommand.filePath || "未指定"}`
                        : `直接插入: ${(newCommand.content || "").replace(/\\n/g, "↵").slice(0, 28) || "(空)"}`;
                    setting.setDesc(descText);
                } else if (bMode === "group") {
                    const subs = Array.isArray(newCommand.subItems) ? newCommand.subItems : [];
                    const names = subs.map((s) => s.icon || s.name).join(" / ") || "空";
                    setting.setDesc(`悬停子栏 (${subs.length} 项): ${names}`);
                } else {
                    const limitLabel = Number(newCommand.maxItems) > 0 ? `${newCommand.maxItems} 条` : "不限";
                    setting.setDesc(`文件夹: ${newCommand.folderPath || "/"} | 图标: ${newCommand.icon || "git-branch"} | 单层上限: ${limitLabel}`);
                }
            } else if (isGroup) {
                const subs = Array.isArray(newCommand.subCommands) ? newCommand.subCommands : [];
                const names = subs.map((s) => s.name).join(" / ") || "空";
                setting.setDesc(`悬停子栏 (${subs.length} 个): ${names}`);
            } else {
                setting.setDesc(`命令 ID: ${newCommand.id || "未指定"}`);
            }

            const rowEl = setting.settingEl;
            const previewEl = document.createElement("span");
            previewEl.className = "cMenuRowIconPreview";
            applyButtonDisplay(previewEl, newCommand.icon, isBranch ? (bMode === "single" ? "sparkles" : "git-branch") : isGroup ? "layers" : "command");

            if (isMultiMode) {
                rowEl.addClass("is-multi-mode");
                const isFolderLocked = itemCat === null;
                const isCatConflict = !isFolderLocked && activeCat !== null && itemCat !== activeCat;
                const isRowDisabled = isFolderLocked || isCatConflict;
                const disabledReason = isFolderLocked
                    ? "动态模板文件夹不支持参与静态合并"
                    : (isCatConflict ? `当前已勾选「${getMergeCategoryLabel(activeCat)}」，暂不支持与「${getMergeCategoryLabel(itemCat)}」跨类型合并` : "");

                let isChecked = false;
                let isIndeterminate = false;
                if (isStaticGrp) {
                    const subSet = this._selectedSubMap.get(idx);
                    const pickedCnt = subSet ? subSet.size : 0;
                    if (pickedCnt > 0 && pickedCnt < staticSubs.length) {
                        isIndeterminate = true;
                    } else if (pickedCnt > 0 && pickedCnt >= staticSubs.length) {
                        isChecked = true;
                    }
                } else {
                    isChecked = this._selectedTopIdxSet.has(idx);
                }

                if (isChecked || isIndeterminate) rowEl.addClass("is-multi-selected");
                if (isRowDisabled) {
                    rowEl.addClass("is-merge-disabled");
                    rowEl.setAttribute("title", disabledReason);
                }

                const cb = document.createElement("input");
                cb.type = "checkbox";
                cb.className = "cMenuMultiCheckbox";
                cb.checked = isChecked;
                cb.indeterminate = isIndeterminate;
                cb.disabled = isRowDisabled;
                if (disabledReason) cb.title = disabledReason;

                const toggleParentSelect = () => {
                    if (isRowDisabled) return;
                    if (isStaticGrp) {
                        const subSet = this._selectedSubMap.get(idx);
                        const allSelected = subSet && subSet.size >= staticSubs.length;
                        if (allSelected) {
                            this._selectedSubMap.delete(idx);
                        } else {
                            const fullSet = new Set();
                            for (let sIdx = 0; sIdx < staticSubs.length; sIdx++) fullSet.add(sIdx);
                            if (fullSet.size > 0) this._selectedSubMap.set(idx, fullSet);
                        }
                    } else {
                        if (this._selectedTopIdxSet.has(idx)) {
                            this._selectedTopIdxSet.delete(idx);
                        } else {
                            this._selectedTopIdxSet.add(idx);
                        }
                    }
                    refreshSettingsOnlyKeepingScroll(this);
                };

                cb.addEventListener("click", (e) => {
                    e.stopPropagation();
                    toggleParentSelect();
                });

                rowEl.addEventListener("click", (e) => {
                    const t = e.target;
                    if (t && typeof t.closest === "function" && t.closest("button, input, .checkbox-container")) return;
                    toggleParentSelect();
                });

                // Keep visibility toggle in multi-select mode so batch show/hide gives instant visual feedback
                setting.addToggle((toggle) => {
                    toggle
                        .setTooltip("在底部工具栏中显示 / 隐藏")
                        .setValue(newCommand.enabled !== false)
                        .onChange((val) => __awaiter(this, void 0, void 0, function* () {
                        newCommand.enabled = val;
                        yield this.plugin.saveSettings();
                        refreshCMenuKeepingScroll(this);
                    }));
                });

                rowEl.insertBefore(previewEl, rowEl.firstChild);
                if (isStaticGrp && staticSubs.length > 0) {
                    const expanded = this._expandedGroupIdxSet.has(idx);
                    const expBtn = document.createElement("button");
                    expBtn.type = "button";
                    expBtn.className = "cMenuExpandBtn";
                    expBtn.textContent = expanded ? "▾" : "▸";
                    expBtn.setAttribute("aria-label", expanded ? "收起子项" : "展开单独勾选子项");
                    expBtn.addEventListener("click", (e) => {
                        e.stopPropagation();
                        if (this._expandedGroupIdxSet.has(idx)) {
                            this._expandedGroupIdxSet.delete(idx);
                        } else {
                            this._expandedGroupIdxSet.add(idx);
                        }
                        refreshSettingsOnlyKeepingScroll(this);
                    });
                    rowEl.insertBefore(expBtn, rowEl.firstChild);
                }
                rowEl.insertBefore(cb, rowEl.firstChild);

                if (isStaticGrp && staticSubs.length > 0 && this._expandedGroupIdxSet.has(idx)) {
                    const subListEl = cMenuCommandsContainer.createDiv({ cls: "cMenuSubPickerList" });
                    const subSet = this._selectedSubMap.get(idx) || new Set();
                    staticSubs.forEach((sub, sIdx) => {
                        const subChecked = subSet.has(sIdx);
                        const subRow = subListEl.createDiv({
                            cls: "cMenuSubPickerRow" + (subChecked ? " is-selected" : "") + (isRowDisabled ? " is-disabled" : ""),
                        });
                        if (disabledReason) subRow.setAttribute("title", disabledReason);

                        const subCb = subRow.createEl("input", {
                            type: "checkbox",
                            cls: "cMenuMultiCheckbox",
                        });
                        subCb.checked = subChecked;
                        subCb.disabled = isRowDisabled;

                        const toggleSubSelect = () => {
                            if (isRowDisabled) return;
                            let curSet = this._selectedSubMap.get(idx);
                            if (!curSet) {
                                curSet = new Set();
                                this._selectedSubMap.set(idx, curSet);
                            }
                            if (curSet.has(sIdx)) {
                                curSet.delete(sIdx);
                                if (curSet.size === 0) this._selectedSubMap.delete(idx);
                            } else {
                                curSet.add(sIdx);
                            }
                            refreshSettingsOnlyKeepingScroll(this);
                        };

                        subCb.addEventListener("click", (e) => {
                            e.stopPropagation();
                            toggleSubSelect();
                        });
                        subRow.addEventListener("click", (e) => {
                            const t = e.target;
                            if (t && typeof t.closest === "function" && t.closest("input")) return;
                            toggleSubSelect();
                        });

                        const subIconEl = subRow.createSpan({ cls: "cMenuRowIconPreview" });
                        applyButtonDisplay(
                            subIconEl,
                            sub.icon,
                            isGroup ? "command" : (sub.sourceType === "file" ? "file-text" : "sparkles")
                        );
                        subRow.createSpan({
                            cls: "cMenuSubPickerName",
                            text: sub.name || sub.id || sub.icon || `子项 ${sIdx + 1}`,
                        });
                        const metaStr = isGroup
                            ? (sub.id || "")
                            : (sub.sourceType === "file"
                                ? (sub.filePath || "")
                                : String(sub.content || "").replace(/\\n/g, "↵").slice(0, 24));
                        if (metaStr) {
                            subRow.createSpan({ cls: "cMenuSubPickerMeta", text: metaStr });
                        }
                    });
                }
                return;
            }

            // Normal mode: prepend explicit drag handle + icon preview
            const handleEl = document.createElement("span");
            handleEl.className = "cMenuDragHandle";
            handleEl.setAttribute("aria-label", "拖动调整工具栏顺序");
            obsidian.setIcon(handleEl, "grip-vertical");

            rowEl.insertBefore(previewEl, rowEl.firstChild);
            rowEl.insertBefore(handleEl, rowEl.firstChild);

            // Native HTML5 Drag & Drop (avoids legacy SortableJS forceFallback issues in Obsidian modals)
            rowEl.setAttribute("draggable", "true");
            rowEl.addEventListener("mousedown", (e) => {
                const t = e.target;
                if (t && typeof t.closest === "function" && t.closest("button, input, .checkbox-container")) {
                    rowEl.setAttribute("draggable", "false");
                } else {
                    rowEl.setAttribute("draggable", "true");
                }
            });
            rowEl.addEventListener("mouseup", () => {
                rowEl.setAttribute("draggable", "true");
            });
            rowEl.addEventListener("dragstart", (e) => {
                dragSrcIdx = idx;
                rowEl.addClass("is-dragging");
                if (e.dataTransfer) {
                    e.dataTransfer.effectAllowed = "move";
                    e.dataTransfer.setData("text/plain", String(idx));
                }
            });
            rowEl.addEventListener("dragover", (e) => {
                if (dragSrcIdx === -1 || dragSrcIdx === idx) return;
                e.preventDefault();
                if (e.dataTransfer) e.dataTransfer.dropEffect = "move";
                const rect = rowEl.getBoundingClientRect();
                const isUpper = (e.clientY - rect.top) < rect.height / 2;
                rowEl.toggleClass("cMenu-drop-before", isUpper);
                rowEl.toggleClass("cMenu-drop-after", !isUpper);
            });
            rowEl.addEventListener("dragleave", () => {
                rowEl.removeClass("cMenu-drop-before");
                rowEl.removeClass("cMenu-drop-after");
            });
            rowEl.addEventListener("drop", (e) => __awaiter(this, void 0, void 0, function* () {
                e.preventDefault();
                if (dragSrcIdx === -1 || dragSrcIdx === idx) {
                    clearDragMarkers();
                    return;
                }
                const rect = rowEl.getBoundingClientRect();
                const isUpper = (e.clientY - rect.top) < rect.height / 2;
                let targetIdx = isUpper ? idx : idx + 1;
                if (dragSrcIdx < targetIdx) targetIdx -= 1;
                const list = this.plugin.settings.menuCommands;
                const [moved] = list.splice(dragSrcIdx, 1);
                list.splice(targetIdx, 0, moved);
                dragSrcIdx = -1;
                clearDragMarkers();
                yield this.plugin.saveSettings();
                refreshCMenuKeepingScroll(this);
            }));
            rowEl.addEventListener("dragend", () => {
                dragSrcIdx = -1;
                clearDragMarkers();
            });

            setting.addToggle((toggle) => {
                toggle
                    .setTooltip("在底部工具栏中显示 / 隐藏")
                    .setValue(newCommand.enabled !== false)
                    .onChange((val) => __awaiter(this, void 0, void 0, function* () {
                    newCommand.enabled = val;
                    yield this.plugin.saveSettings();
                    refreshCMenuKeepingScroll(this);
                }));
            });
            if (isBranch && bMode === "single" && newCommand.sourceType === "file" && newCommand.filePath) {
                setting.addButton((openBtn) => {
                    openBtn
                        .setIcon("file-edit")
                        .setTooltip(`在编辑器中打开模板：${newCommand.filePath}`)
                        .onClick(() => __awaiter(this, void 0, void 0, function* () {
                        yield openMarkdownFileInEditor(this.app, newCommand.filePath, true);
                    }));
                });
            }
            setting.addButton((editButton) => {
                editButton
                    .setIcon("pencil")
                    .setTooltip("编辑按钮")
                    .onClick(() => {
                    new UnifiedButtonModal(
                        this.app,
                        this.plugin,
                        newCommand,
                        () => __awaiter(this, void 0, void 0, function* () {
                            yield this.plugin.saveSettings();
                            refreshCMenuKeepingScroll(this);
                        }),
                        {
                            onDissolve: (singles) => __awaiter(this, void 0, void 0, function* () {
                                const list = this.plugin.settings.menuCommands;
                                const pos = list.indexOf(newCommand);
                                const grpName = newCommand.name || "合并组";
                                if (pos >= 0) {
                                    list.splice(pos, 1, ...singles);
                                } else {
                                    list.push(...singles);
                                }
                                yield this.plugin.saveSettings();
                                refreshCMenuKeepingScroll(this);
                                new obsidian.Notice(`已将「${grpName}」解散为 ${singles.length} 个单按钮`);
                            }),
                        }
                    ).open();
                });
            });
            setting.addButton((deleteButton) => {
                deleteButton
                    .setIcon("cMenuDelete")
                    .setTooltip("删除（移入回收站）")
                    .setClass("cMenuSettingsButton")
                    .setClass("cMenuSettingsButtonDelete")
                    .onClick(() => __awaiter(this, void 0, void 0, function* () {
                    const list = this.plugin.settings.menuCommands;
                    const delIdx = list.indexOf(newCommand);
                    const removedSnap = cloneButtonItem(newCommand);
                    const prevHistorySnap = cloneButtonItem(this.plugin.settings.deletedHistory || []);
                    if (delIdx >= 0) {
                        list.splice(delIdx, 1);
                    } else {
                        list.remove(newCommand);
                    }
                    recordDeletedToHistory(this.plugin, removedSnap, delIdx >= 0 ? delIdx : idx);
                    yield this.plugin.saveSettings();
                    refreshCMenuKeepingScroll(this);
                    showUndoDeleteNotice(`已移入回收站：${removedSnap.name || removedSnap.id}`, () => __awaiter(this, void 0, void 0, function* () {
                        const curList = this.plugin.settings.menuCommands;
                        const insertAt = delIdx >= 0 && delIdx <= curList.length ? delIdx : curList.length;
                        curList.splice(insertAt, 0, cloneButtonItem(removedSnap));
                        this.plugin.settings.deletedHistory = prevHistorySnap;
                        yield this.plugin.saveSettings();
                        refreshCMenuKeepingScroll(this);
                        new obsidian.Notice(`已撤销删除「${removedSnap.name || removedSnap.id}」`);
                    }));
                }));
            });
            setting.nameEl;
        });""",
        ),
        # 7. Register custom icons, branch commands, horizontal multi-level processor & highlight color in onload()
        (
            "onload_hook",
            "            addIcons();",
            "            addIcons();\n            registerCustomLocalIcons();\n            registerBranchCommands(this);\n            registerBranchHorizontalProcessor(this);\n            applyHighlightColorStyle(this.settings.highlightColor);",
        ),
        (
            "onunload_hook",
            "    onunload() {\n        selfDestruct();",
            '    onunload() {\n        selfDestruct();\n        applyHighlightColorStyle("");\n        const oldPop = document.getElementById("cMenuStatusPopover");\n        if (oldPop) oldPop.remove();',
        ),
        # 7a. Replace broken obsidian.Menu(menu.dom) status bar popup with native DOM popover + live Bottom slider
        (
            "status_bar_popover",
            """    setupStatusBar() {
        this.statusBarIcon = this.addStatusBarItem();
        this.statusBarIcon.addClass("cMenu-statusbar-button");
        obsidian.setIcon(this.statusBarIcon, "cMenu");
        this.registerDomEvent(this.statusBarIcon, "click", () => {
            const statusBarRect = this.statusBarIcon.parentElement.getBoundingClientRect();
            const statusBarIconRect = this.statusBarIcon.getBoundingClientRect();
            const menu = new obsidian.Menu(this.app).addItem((item) => {
                item.setTitle("显示 / 隐藏工具栏");
                const itemDom = item.dom;
                const toggleComponent = new obsidian.ToggleComponent(itemDom)
                    .setValue(this.settings.cMenuVisibility)
                    .setDisabled(true);
                const toggle = () => __awaiter(this, void 0, void 0, function* () {
                    this.settings.cMenuVisibility = !this.settings.cMenuVisibility;
                    toggleComponent.setValue(this.settings.cMenuVisibility);
                    this.settings.cMenuVisibility == true
                        ? setTimeout(() => {
                            dispatchEvent(new Event("cMenu-NewCommand"));
                        }, 100)
                        : setMenuVisibility(this.settings.cMenuVisibility);
                    selfDestruct();
                    yield this.saveSettings();
                });
                item.onClick((e) => {
                    e.preventDefault();
                    e.stopImmediatePropagation();
                    toggle();
                });
            });
            const menuDom = menu.dom;
            menuDom.addClass("cMenu-statusbar-menu");
            const item = menuDom.createDiv("menu-item");
            item.createDiv({ cls: "menu-item-icon" });
            item.createDiv({ text: "距底部高度", cls: "menu-item-title" });
            item.onClickEvent((e) => e.stopPropagation());
            new obsidian.SliderComponent(item)
                .setLimits(2, 18, 0.25)
                .setValue(this.settings.cMenuBottomValue)
                .onChange(obsidian.debounce((value) => __awaiter(this, void 0, void 0, function* () {
                console.log(`%c${value}em`, "color: Violet");
                this.settings.cMenuBottomValue = value;
                setBottomValue(this.settings.cMenuBottomValue, this.settings.cMenuNumRows);
                yield this.saveSettings();
            }), 100, true))
                .setDynamicTooltip();
            const buttonItem = menuDom.createDiv({ cls: "menu-item buttonitem" });
            const addButton = new obsidian.ButtonComponent(buttonItem);
            const deleteButton = new obsidian.ButtonComponent(buttonItem);
            const refreshButton = new obsidian.ButtonComponent(buttonItem);
            addButton
                .setIcon("cMenuAdd")
                .setClass("cMenuSettingsButton")
                .setClass("cMenuSettingsButtonAdd")
                .setClass("cMenuStatusButton")
                .setTooltip("添加命令")
                .onClick(() => {
                new CommandPicker(this).open();
            });
            this.settings.menuCommands.forEach((newCommand) => {
                deleteButton
                    .setIcon("cMenuDelete")
                    .setClass("cMenuSettingsButton")
                    .setClass("cMenuSettingsButtonDelete")
                    .setTooltip("删除")
                    .onClick(() => __awaiter(this, void 0, void 0, function* () {
                    this.settings.menuCommands.remove(newCommand);
                    yield this.saveSettings();
                    setTimeout(() => {
                        dispatchEvent(new Event("cMenu-NewCommand"));
                    }, 100);
                    console.log(`%cCommand '${newCommand.name}' was removed from cMenu`, "color: #989cab");
                }));
            });
            refreshButton
                .setIcon("cMenuReload")
                .setClass("cMenuSettingsButton")
                .setClass("cMenuSettingsButtonRefresh")
                .setTooltip("刷新")
                .onClick(() => __awaiter(this, void 0, void 0, function* () {
                setTimeout(() => {
                    dispatchEvent(new Event("cMenu-NewCommand"));
                }, 100);
                console.log(`%ccMenu refreshed`, "color: Violet");
            }));
            menu.showAtPosition({
                x: statusBarIconRect.right + 5,
                y: statusBarRect.top - 5,
            });
        });
    }""",
            """    setupStatusBar() {
        this.statusBarIcon = this.addStatusBarItem();
        this.statusBarIcon.addClass("cMenu-statusbar-button");
        this.statusBarIcon.setAttribute("aria-label", "cMenu neo 快捷控制（实时调节高度）");
        obsidian.setIcon(this.statusBarIcon, "cMenu");
        const closePopover = () => {
            const existing = document.getElementById("cMenuStatusPopover");
            if (existing) existing.remove();
            if (this._cMenuOutsideHandler) {
                document.removeEventListener("pointerdown", this._cMenuOutsideHandler, true);
                this._cMenuOutsideHandler = null;
            }
            if (this._cMenuEscHandler) {
                document.removeEventListener("keydown", this._cMenuEscHandler, true);
                this._cMenuEscHandler = null;
            }
        };
        const debouncedSave = obsidian.debounce(() => {
            this.saveSettings();
        }, 250, true);
        this.registerDomEvent(this.statusBarIcon, "click", (evt) => {
            evt.stopPropagation();
            if (document.getElementById("cMenuStatusPopover")) {
                closePopover();
                return;
            }
            const statusBarRect = this.statusBarIcon.parentElement
                ? this.statusBarIcon.parentElement.getBoundingClientRect()
                : this.statusBarIcon.getBoundingClientRect();
            const iconRect = this.statusBarIcon.getBoundingClientRect();
            const pop = document.body.createDiv({ attr: { id: "cMenuStatusPopover" } });
            pop.style.bottom = `${Math.max(28, window.innerHeight - statusBarRect.top + 6)}px`;
            pop.style.right = `${Math.max(8, window.innerWidth - iconRect.right)}px`;
            pop.addEventListener("pointerdown", (e) => e.stopPropagation());

            // Row 1: Visibility toggle
            const visRow = pop.createDiv({ cls: "cMenuPopRow" });
            visRow.createSpan({ text: "显示 / 隐藏工具栏" });
            new obsidian.ToggleComponent(visRow)
                .setValue(this.settings.cMenuVisibility)
                .onChange((val) => __awaiter(this, void 0, void 0, function* () {
                this.settings.cMenuVisibility = val;
                if (val) {
                    setTimeout(() => {
                        dispatchEvent(new Event("cMenu-NewCommand"));
                    }, 50);
                } else {
                    setMenuVisibility(false);
                    selfDestruct();
                }
                yield this.saveSettings();
            }));

            // Row 2: Live Bottom Height Slider (real-time 0ms update)
            const sliderBlock = pop.createDiv({ cls: "cMenuPopSliderBlock" });
            const sliderHead = sliderBlock.createDiv({ cls: "cMenuPopRow" });
            sliderHead.createSpan({ text: "距底部高度" });
            const curVal = Number(this.settings.cMenuBottomValue || 4.25);
            const valBadge = sliderHead.createSpan({
                cls: "cMenuPopValue",
                text: `${curVal.toFixed(2)} em`,
            });
            const sliderEl = sliderBlock.createEl("input", {
                cls: "slider cMenuPopSlider",
                attr: {
                    type: "range",
                    min: "0.5",
                    max: "18",
                    step: "0.25",
                    value: String(curVal),
                },
            });
            const updateSliderFill = (v) => {
                const pct = Math.max(0, Math.min(100, ((v - 0.5) / (18 - 0.5)) * 100));
                sliderEl.style.setProperty("--cmenu-pct", `${pct.toFixed(2)}%`);
            };
            updateSliderFill(curVal);
            const setDragging = (active) => {
                const bar = document.getElementById("cMenuModalBar");
                if (bar) bar.toggleClass("cMenu-dragging-bottom", active);
            };
            sliderEl.addEventListener("pointerdown", () => setDragging(true));
            sliderEl.addEventListener("pointerup", () => setDragging(false));
            sliderEl.addEventListener("pointercancel", () => setDragging(false));
            sliderEl.addEventListener("input", () => {
                const v = parseFloat(sliderEl.value);
                if (isNaN(v)) return;
                this.settings.cMenuBottomValue = v;
                valBadge.setText(`${v.toFixed(2)} em`);
                updateSliderFill(v);
                setBottomValue(v, this.settings.cMenuNumRows);
                debouncedSave();
            });
            sliderEl.addEventListener("change", () => __awaiter(this, void 0, void 0, function* () {
                setDragging(false);
                const v = parseFloat(sliderEl.value);
                if (!isNaN(v)) {
                    this.settings.cMenuBottomValue = v;
                    valBadge.setText(`${v.toFixed(2)} em`);
                    updateSliderFill(v);
                    setBottomValue(v, this.settings.cMenuNumRows);
                    yield this.saveSettings();
                }
            }));

            // Row 3: Quick action buttons
            const actionsRow = pop.createDiv({ cls: "cMenuPopActions" });
            new obsidian.ButtonComponent(actionsRow)
                .setIcon("plus")
                .setTooltip("添加按钮（命令 / 符号 / 模板）")
                .onClick(() => {
                closePopover();
                new UnifiedButtonModal(this.app, this, null, (newItem) => __awaiter(this, void 0, void 0, function* () {
                    this.settings.menuCommands.push(newItem);
                    yield this.saveSettings();
                    setTimeout(() => {
                        dispatchEvent(new Event("cMenu-NewCommand"));
                    }, 100);
                })).open();
            });
            new obsidian.ButtonComponent(actionsRow)
                .setIcon("refresh-cw")
                .setTooltip("刷新工具栏")
                .onClick(() => {
                dispatchEvent(new Event("cMenu-NewCommand"));
            });
            new obsidian.ButtonComponent(actionsRow)
                .setIcon("settings")
                .setTooltip("打开 cMenu neo 设置")
                .onClick(() => {
                closePopover();
                if (this.app.setting && typeof this.app.setting.open === "function") {
                    this.app.setting.open();
                    this.app.setting.openTabById(this.manifest.id);
                }
            });

            this._cMenuOutsideHandler = (e) => {
                const t = e.target;
                if (pop.contains(t) || this.statusBarIcon.contains(t)) return;
                closePopover();
            };
            this._cMenuEscHandler = (e) => {
                if (e.key === "Escape") closePopover();
            };
            setTimeout(() => {
                document.addEventListener("pointerdown", this._cMenuOutsideHandler, true);
                document.addEventListener("keydown", this._cMenuEscHandler, true);
            }, 0);
        });
    }""",
        ),
        # 7b. Include "分支与对比" hover group in DEFAULT_SETTINGS so fresh installs (shared plugin) get it out of the box
        (
            "default_branch_group",
            """        {
            id: "cmenu-branch:default-templates",
            name: "模板分支",
            icon: "git-branch",
            type: "template-branch",
            folderPath: "模板",
            maxItems: 0,
            enabled: true,
        },""",
            """        {
            id: "cmenu-group:branch-compare",
            name: "分支与对比",
            icon: "branch-fork-glyph",
            type: "command-group",
            enabled: true,
            subCommands: [
                { id: "cmenu-neo:insert-branch-mind", name: "圆角曲线分支", icon: "branch-mind-glyph" },
                { id: "cmenu-neo:insert-branch-tree", name: "直角折线分支", icon: "branch-tree-glyph" },
                { id: "cmenu-neo:insert-branch-fork", name: "尖角射线分叉", icon: "branch-fork-glyph" },
                { id: "cmenu-neo:insert-branch-brace", name: "大括号分支", icon: "branch-brace-glyph" },
                { id: "cmenu-neo:insert-branch-compare", name: "多列并排对比", icon: "branch-compare-glyph" },
            ],
        },
        {
            id: "cmenu-branch:default-templates",
            name: "模板分支",
            icon: "git-branch",
            type: "template-branch",
            folderPath: "模板",
            maxItems: 0,
            enabled: true,
        },""",
        ),
        # 8. Add wavy to commandsMap
        (
            "commands_map_wavy",
            """            underline: {
                char: 3,
                line: 0,
                prefix: "<u>",
                suffix: "</u>",
            },""",
            """            underline: {
                char: 3,
                line: 0,
                prefix: "<u>",
                suffix: "</u>",
            },
            wavy: {
                char: 44,
                line: 0,
                prefix: '<u style="text-decoration: underline wavy;">',
                suffix: "</u>",
            },""",
        ),
        # 9. Replace donation footer with local credit (Chetachi + Gemini Neon)
        (
            "settings_footer_credit",
            """        const cDonationDiv = containerEl.createEl("div", {
            cls: "cDonationSection",
        });
        const credit = createEl("p");
        const donateText = createEl("p");
        donateText.appendText("If you like this Plugin and are considering donating to support continued development, use the button below!");
        credit.appendText("Created with ❤️ by Chetachi");
        credit.setAttribute("style", "color: var(--text-muted)");
        cDonationDiv.appendChild(donateText);
        cDonationDiv.appendChild(credit);
        cDonationDiv.appendChild(createDonateButton("https://www.buymeacoffee.com/chetachi"));""",
            """        const cDonationDiv = containerEl.createEl("div", {
            cls: "cDonationSection",
        });
        const credit = createEl("p");
        const modCredit = createEl("p");
        credit.appendText("原版 cMenu 由 Chetachi 开发");
        credit.setAttribute("style", "color: var(--text-muted); margin-bottom: 4px;");
        modCredit.appendText("新版本适配与功能增强改造（cMenu neo）由 SkyWanderD506（借助 Gemini Neon）完成");
        modCredit.setAttribute("style", "color: var(--text-muted); margin-top: 0;");
        cDonationDiv.appendChild(credit);
        cDonationDiv.appendChild(modCredit);""",
        ),
    ]

    for name, target, repl in replacements:
        cnt = content.count(target)
        if cnt != 1:
            raise RuntimeError(f"Groups anchor '{name}' expected 1 match, found {cnt}")
        content = content.replace(target, repl, 1)

    content = content + f"\n{GROUPS_MARKER}\n"
    with main_js_path.open("w", encoding="utf-8", newline="") as f:
        f.write(normalize_eol(content, eol))
    return "groups_patched"


def migrate_default_groups(data_path: pathlib.Path) -> str:
    if not data_path.exists():
        return "no_data_json"
    data = json.loads(data_path.read_text(encoding="utf-8"))
    changed = False

    if not data.get("_groupsInitialized"):
        cmds = data.get("menuCommands", [])
        grouped_ids = {
            "cmenu-neo:superscript",
            "cmenu-neo:subscript",
            "cmenu-neo:underline",
            "cmenu-neo:editor:toggle-strikethrough",
            "cmenu-neo:wavy",
            "cmenu-neo:editor:toggle-highlight",
        }
        remaining = [c for c in cmds if not (isinstance(c, dict) and c.get("id") in grouped_ids)]

        group_script = {
            "id": "cmenu-group:scripts",
            "name": "上下标",
            "icon": "superscript-glyph",
            "type": "command-group",
            "enabled": True,
            "subCommands": [
                {"id": "cmenu-neo:superscript", "name": "上标", "icon": "superscript-glyph"},
                {"id": "cmenu-neo:subscript", "name": "下标", "icon": "subscript-glyph"},
            ],
        }
        group_lines = {
            "id": "cmenu-group:lines-highlight",
            "name": "线条与高亮",
            "icon": "underline-glyph",
            "type": "command-group",
            "enabled": True,
            "subCommands": [
                {"id": "cmenu-neo:underline", "name": "下划线", "icon": "underline-glyph"},
                {"id": "cmenu-neo:editor:toggle-strikethrough", "name": "删除线", "icon": "strikethrough-glyph"},
                {"id": "cmenu-neo:wavy", "name": "波浪线", "icon": "wavy-glyph"},
                {"id": "cmenu-neo:editor:toggle-highlight", "name": "高亮", "icon": "highlight-glyph"},
            ],
        }

        insert_pos = 2 if len(remaining) >= 2 else len(remaining)
        remaining.insert(insert_pos, group_lines)
        remaining.insert(insert_pos + 1, group_script)

        data["menuCommands"] = remaining
        data["cMenuNumRows"] = max(8, len([c for c in remaining if c.get("enabled", True) is not False]))
        data.setdefault("highlightColor", "")
        data["_groupsInitialized"] = True
        changed = True

    if not data.get("_branchGroupInitialized"):
        cmds = data.get("menuCommands", [])
        has_branch_group = any(isinstance(c, dict) and c.get("id") == "cmenu-group:branch-compare" for c in cmds)
        if not has_branch_group:
            branch_group = {
                "id": "cmenu-group:branch-compare",
                "name": "分支与对比",
                "icon": "branch-fork-glyph",
                "type": "command-group",
                "enabled": True,
                "subCommands": [
                    {"id": "cmenu-neo:insert-branch-mind", "name": "圆角曲线分支", "icon": "branch-mind-glyph"},
                    {"id": "cmenu-neo:insert-branch-tree", "name": "直角折线分支", "icon": "branch-tree-glyph"},
                    {"id": "cmenu-neo:insert-branch-fork", "name": "尖角射线分叉", "icon": "branch-fork-glyph"},
                    {"id": "cmenu-neo:insert-branch-brace", "name": "大括号分支", "icon": "branch-brace-glyph"},
                    {"id": "cmenu-neo:insert-branch-compare", "name": "多列并排对比", "icon": "branch-compare-glyph"},
                ],
            }
            tpl_idx = next((i for i, c in enumerate(cmds) if isinstance(c, dict) and c.get("type") == "template-branch"), len(cmds))
            cmds.insert(tpl_idx, branch_group)
            data["menuCommands"] = cmds
            visible_count = len([c for c in cmds if c.get("enabled", True) is not False])
            if data.get("cMenuNumRows", 0) < visible_count and visible_count <= 14:
                data["cMenuNumRows"] = visible_count
        data["_branchGroupInitialized"] = True
        changed = True

    if not changed:
        return "already_initialized"

    with data_path.open("w", encoding="utf-8", newline="") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return "groups_updated"


def main() -> int:
    parser = argparse.ArgumentParser(description="Add hover command groups, wavy underline, and highlight color to cMenu (Local)")
    parser.add_argument("--plugin-dir", required=True, type=pathlib.Path)
    args = parser.parse_args()

    main_js = args.plugin_dir / "main.js"
    styles_css = args.plugin_dir / "styles.css"
    data_json = args.plugin_dir / "data.json"

    print("main.js:", patch_main_js(main_js))
    print("styles.css:", patch_styles_css(styles_css))
    print("data.json:", migrate_default_groups(data_json))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
