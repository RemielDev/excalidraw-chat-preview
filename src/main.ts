import { App, Menu, Notice, Plugin, PluginSettingTab, Setting, TAbstractFile, TFile } from "obsidian";

type Scheme = "obsidian" | "ircs" | "oblink";

interface Settings {
  scheme: Scheme;
  scale: number;
}

const DEFAULTS: Settings = { scheme: "obsidian", scale: 1 };

/** The parts of the Excalidraw plugin's automation API this plugin uses. */
interface ExcalidrawAutomate {
  reset(): void;
  createPNG(templatePath: string, scale: number): Promise<Blob>;
}

/** Obsidian's app object as seen from here: other plugins are not in the public typings. */
interface AppWithPlugins {
  plugins?: { plugins?: Record<string, { ea?: ExcalidrawAutomate } | undefined> };
}

function isDrawing(file: TAbstractFile | null): file is TFile {
  return file instanceof TFile && (file.extension === "excalidraw" || file.path.endsWith(".excalidraw.md"));
}

function drawingName(file: TFile): string {
  return file.name.replace(/\.md$/, "").replace(/\.excalidraw$/, "");
}

export default class ExcalidrawChatPreview extends Plugin {
  settings: Settings = DEFAULTS;

  async onload() {
    const saved = (await this.loadData()) as Partial<Settings> | null;
    this.settings = { ...DEFAULTS, ...(saved ?? {}) };
    this.addSettingTab(new ChatPreviewSettings(this.app, this));

    this.addCommand({
      id: "copy-image",
      name: "Copy drawing as image",
      checkCallback: (checking) => this.withActive(checking, (f) => this.copyImage(f)),
    });
    this.addCommand({
      id: "copy-link",
      name: "Copy link for AI chats",
      checkCallback: (checking) => this.withActive(checking, (f) => this.copyLink(f)),
    });
    this.addCommand({
      id: "copy-image-and-link",
      name: "Copy drawing as image, then link",
      checkCallback: (checking) =>
        this.withActive(checking, async (f) => {
          await this.copyLink(f, false);
          await this.copyImage(f);
        }),
    });

    this.registerEvent(
      this.app.workspace.on("file-menu", (menu: Menu, file: TAbstractFile) => {
        if (!isDrawing(file)) return;
        menu.addItem((i) => i.setTitle("Copy drawing as image").setIcon("image").onClick(() => this.copyImage(file)));
        menu.addItem((i) => i.setTitle("Copy link for AI chats").setIcon("link").onClick(() => this.copyLink(file)));
      })
    );
  }

  withActive(checking: boolean, run: (f: TFile) => unknown): boolean {
    const file = this.app.workspace.getActiveFile();
    if (!isDrawing(file)) return false;
    if (!checking) run(file);
    return true;
  }

  linkFor(file: TFile): string {
    const vault = this.app.vault.getName();
    if (this.settings.scheme === "obsidian") {
      return `obsidian://open?vault=${encodeURIComponent(vault)}&file=${encodeURIComponent(file.path)}`;
    }
    const path = file.path.split("/").map(encodeURIComponent).join("/");
    return `${this.settings.scheme}://obsidian/${encodeURIComponent(vault)}/${path}`;
  }

  async copyLink(file: TFile, notify = true) {
    await navigator.clipboard.writeText(`[${drawingName(file)}](${this.linkFor(file)})`);
    if (notify) new Notice("Link copied");
  }

  async copyImage(file: TFile) {
    const ea = (this.app as unknown as AppWithPlugins).plugins?.plugins?.["obsidian-excalidraw-plugin"]?.ea;
    if (!ea) {
      new Notice("Excalidraw Chat Preview needs the Excalidraw plugin enabled.");
      return;
    }
    const notice = new Notice("Rendering drawing…", 0);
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
}

class ChatPreviewSettings extends PluginSettingTab {
  constructor(app: App, private plugin: ExcalidrawChatPreview) {
    super(app, plugin);
  }

  display(): void {
    const { containerEl } = this;
    containerEl.empty();
    new Setting(containerEl)
      .setName("Link type")
      .setDesc(
        "Obsidian links work in most apps. The Claude desktop app opens only ircs:// links from chat: pick ircs and run the link helper from this plugin's GitHub repo (macOS)."
      )
      .addDropdown((d) =>
        d
          .addOptions({ obsidian: "obsidian://", ircs: "ircs:// (Claude desktop + link helper)", oblink: "oblink:// (link helper)" })
          .setValue(this.plugin.settings.scheme)
          .onChange(async (v) => {
            this.plugin.settings.scheme = v as Scheme;
            await this.plugin.saveSettings();
          })
      );
    new Setting(containerEl)
      .setName("Image scale")
      .setDesc("Size of copied images. 1 is the drawing's own size.")
      .addSlider((s) =>
        s
          .setLimits(0.5, 3, 0.5)
          .setValue(this.plugin.settings.scale)
          .onChange(async (v) => {
            this.plugin.settings.scale = v;
            await this.plugin.saveSettings();
          })
      );
  }
}
