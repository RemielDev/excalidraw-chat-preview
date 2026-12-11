# excalidraw-chat-preview

Show Excalidraw drawings inside AI chats (Claude, Codex and others) and open them in Obsidian with one click.

![example](docs/example.svg)

When an agent makes or edits an Excalidraw drawing, you usually get a file path or a shell command to run. With this skill the agent shows the drawing itself in the chat, and clicking it opens the note in Obsidian.

## What's in it

- **`exprev`**: one script, no setup beyond [uv](https://docs.astral.sh/uv/).
  - `exprev widget FILE`: an HTML card for inline chat widgets (Claude's `show_widget`). Clicking the card opens the drawing in Obsidian.
  - `exprev link FILE [LABEL]`: a Markdown link that opens the note in Obsidian.
  - `exprev png FILE`: a full-fidelity PNG rendered by Obsidian's own Excalidraw plugin, embedded images included. Needs Obsidian running and the [Obsidian CLI](https://help.obsidian.md/cli).
  - `exprev html FILE`: a standalone preview page that links to Obsidian.
  - `exprev svg FILE`: a compact SVG (clean shapes, text and arrows; embedded images become grey boxes).
- **An agent skill** (`skills/excalidraw-chat-preview/SKILL.md`) that tells Claude Code and Codex when and how to use it.
- **An Obsidian plugin** that copies a drawing as an image or a link for any chat.
- **A macOS link helper** (`macos/install-link-handler.sh`) for chat apps that won't open `obsidian://` links.

Reads `.excalidraw` files and `.excalidraw.md` notes from the Obsidian Excalidraw plugin, plain or compressed.

## Obsidian plugin

The **Excalidraw Chat Preview** plugin adds commands (and right-click menu items on drawings) to paste a drawing into any AI chat:

- **Copy drawing as image**: renders the drawing with the Excalidraw plugin, embedded images included, and puts it on the clipboard. Paste it into Claude, ChatGPT, Codex or anything else.
- **Copy link for AI chats**: a Markdown link that opens the drawing in Obsidian.
- **Copy drawing as image, then link**: both, for a chat that takes an image and a link.

Settings: link type (`obsidian://`, or `ircs://` for the Claude desktop app with the link helper below) and image scale. Needs the [Excalidraw plugin](https://github.com/zsviczian/obsidian-excalidraw-plugin). Desktop only.

To install by hand, copy `main.js` and `manifest.json` from the latest release into `<vault>/.obsidian/plugins/excalidraw-chat-preview/` and enable it under Community plugins.

## Install the agent skill

```bash
git clone https://github.com/RemielDev/excalidraw-chat-preview
cd excalidraw-chat-preview
./install.sh
```

`install.sh` links the skill into `~/.claude/skills` (Claude Code) and `~/.agents/skills` (Codex), and puts `exprev` in `~/.local/bin`.

### Claude desktop app on macOS

The Claude desktop app doesn't open `obsidian://` links from chat, but it does open `ircs://` links. The helper app claims `ircs://` (and `oblink://`) and forwards them to Obsidian without opening a browser:

```bash
./macos/install-link-handler.sh --claim-ircs
```

Then set `EXPREV_SCHEME=ircs` in your shell profile. Skip `--claim-ircs` if you use an IRC client.

## Use without an agent

```bash
exprev link "~/Vault/Diagrams/flow.excalidraw.md"
exprev html "~/Vault/Diagrams/flow.excalidraw.md" -o flow.html
```

## How it works

Links point at the drawing's vault (found from Obsidian's own vault list) with `obsidian://open?vault=…&file=…`. The helper app turns `ircs://obsidian/<vault>/<path>` into the same link. Chat apps generally block local images in messages, so the widget draws the drawing as inline SVG instead of embedding a picture.

## License

MIT
