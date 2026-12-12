"use strict";
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __export = (target, all) => {
  for (var name in all)
    __defProp(target, name, { get: all[name], enumerable: true });
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);

// src/main.ts
var main_exports = {};
__export(main_exports, {
  default: () => ExcalidrawChatPreview
});
module.exports = __toCommonJS(main_exports);
var import_obsidian = require("obsidian");
var DEFAULTS = { scheme: "obsidian", scale: 1 };
function isDrawing(file) {
  return file instanceof import_obsidian.TFile && (file.extension === "excalidraw" || file.path.endsWith(".excalidraw.md"));
}
function drawingName(file) {
  return file.name.replace(/\.md$/, "").replace(/\.excalidraw$/, "");
}
var ExcalidrawChatPreview = class extends import_obsidian.Plugin {
  constructor() {
    super(...arguments);
    this.settings = DEFAULTS;
  }
  async onload() {
    const saved = await this.loadData();
    this.settings = { ...DEFAULTS, ...saved ?? {} };
    this.addSettingTab(new ChatPreviewSettings(this.app, this));
    this.addCommand({
      id: "copy-image",
      name: "Copy drawing as image",
      checkCallback: (checking) => this.withActive(checking, (f) => this.copyImage(f))
    });
    this.addCommand({
      id: "copy-link",
      name: "Copy link for AI chats",
      checkCallback: (checking) => this.withActive(checking, (f) => this.copyLink(f))
    });
    this.addCommand({
      id: "copy-image-and-link",
      name: "Copy drawing as image, then link",
      checkCallback: (checking) => this.withActive(checking, async (f) => {
        await this.copyLink(f, false);
        await this.copyImage(f);
      })
    });
    this.registerEvent(
      this.app.workspace.on("file-menu", (menu, file) => {
        if (!isDrawing(file)) return;
        menu.addItem((i) => i.setTitle("Copy drawing as image").setIcon("image").onClick(() => this.copyImage(file)));
        menu.addItem((i) => i.setTitle("Copy link for AI chats").setIcon("link").onClick(() => this.copyLink(file)));
      })
    );
  }
  withActive(checking, run) {
    const file = this.app.workspace.getActiveFile();
    if (!isDrawing(file)) return false;
    if (!checking) run(file);
    return true;
  }
  linkFor(file) {
    const vault = this.app.vault.getName();
    if (this.settings.scheme === "obsidian") {
      return `obsidian://open?vault=${encodeURIComponent(vault)}&file=${encodeURIComponent(file.path)}`;
    }
    const path = file.path.split("/").map(encodeURIComponent).join("/");
    return `${this.settings.scheme}://obsidian/${encodeURIComponent(vault)}/${path}`;
  }
  async copyLink(file, notify = true) {
    await navigator.clipboard.writeText(`[${drawingName(file)}](${this.linkFor(file)})`);
    if (notify) new import_obsidian.Notice("Link copied");
  }
  async copyImage(file) {
    const ea = this.app.plugins?.plugins?.["obsidian-excalidraw-plugin"]?.ea;
    if (!ea) {
      new import_obsidian.Notice("Excalidraw Chat Preview needs the Excalidraw plugin enabled.");
      return;
    }
    const notice = new import_obsidian.Notice("Rendering drawing\u2026", 0);
    try {
      ea.reset();
      const blob = await ea.createPNG(file.path, this.settings.scale);
      await navigator.clipboard.write([new ClipboardItem({ "image/png": blob })]);
      notice.setMessage("Drawing copied. Paste it into your chat.");
    } catch (e) {
      notice.setMessage(`Couldn't copy the drawing: ${e instanceof Error ? e.message : String(e)}`);
    }
    window.setTimeout(() => notice.hide(), 2500);
  }
  async saveSettings() {
    await this.saveData(this.settings);
  }
};
var ChatPreviewSettings = class extends import_obsidian.PluginSettingTab {
  constructor(app, plugin) {
    super(app, plugin);
    this.plugin = plugin;
  }
  display() {
    const { containerEl } = this;
    containerEl.empty();
    new import_obsidian.Setting(containerEl).setName("Link type").setDesc(
      "Obsidian links work in most apps. The Claude desktop app opens only ircs:// links from chat: pick ircs and run the link helper from this plugin's GitHub repo (macOS)."
    ).addDropdown(
      (d) => d.addOptions({ obsidian: "obsidian://", ircs: "ircs:// (Claude desktop + link helper)", oblink: "oblink:// (link helper)" }).setValue(this.plugin.settings.scheme).onChange(async (v) => {
        this.plugin.settings.scheme = v;
        await this.plugin.saveSettings();
      })
    );
    new import_obsidian.Setting(containerEl).setName("Image scale").setDesc("Size of copied images. 1 is the drawing's own size.").addSlider(
      (s) => s.setLimits(0.5, 3, 0.5).setValue(this.plugin.settings.scale).onChange(async (v) => {
        this.plugin.settings.scale = v;
        await this.plugin.saveSettings();
      })
    );
  }
};
