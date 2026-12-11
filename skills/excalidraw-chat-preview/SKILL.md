---
name: excalidraw-chat-preview
description: Show an Excalidraw drawing inside the chat and give a one-click link that opens it in Obsidian. Use whenever you create, update or mention an Excalidraw drawing (.excalidraw or .excalidraw.md), or the user asks to see, preview, embed or open one.
---

# Excalidraw chat preview

`scripts/exprev.py` (run it directly; it needs `uv`, which installs its one dependency) turns a drawing into a preview and a link. FILE is the drawing's path.

## Every time you deliver a drawing

1. **Show it.**
   - If you have an inline widget tool (Claude's `show_widget`): run `scripts/exprev.py widget FILE` and pass the output as the widget code unchanged. Clicking the card opens the drawing in Obsidian.
   - Without one (Codex, terminals, other apps): run `scripts/exprev.py png FILE` when Obsidian is running (full fidelity), else `scripts/exprev.py html FILE`, and show or attach the result the way your app shows images or files. In apps that render Markdown images from local paths, `![name](/absolute/path.png)` works.
2. **Link it.** Add the line from `scripts/exprev.py link FILE`. It is a Markdown link that opens the note in Obsidian.

Chat apps differ in which links they open:

- `obsidian://` links (the default) work in terminals, Codex and most Markdown apps.
- The Claude desktop app does not open `obsidian://` links from chat. On macOS, run `macos/install-link-handler.sh --claim-ircs` once from this repo, then set `EXPREV_SCHEME=ircs` (or pass `--scheme ircs`) so links and widget clicks go through the helper app.

## Notes

- Never give the link as a shell command to run.
- The SVG preview draws clean shapes, text and arrows; embedded images show as grey boxes. Use `png` when images matter.
- The widget output is about as long as the drawing's text. For very text-heavy sheets (over about 20 KB), prefer `png` or `html` over `widget`.
- Files outside an Obsidian vault get a `file://` link.
