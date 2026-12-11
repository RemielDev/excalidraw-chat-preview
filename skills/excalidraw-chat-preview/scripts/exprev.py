#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.9"
# dependencies = ["lzstring"]
# ///
"""exprev: show Excalidraw drawings inside AI chats and open them in Obsidian with one click.

  exprev svg    FILE            compact SVG of the drawing (clean shapes, text, arrows)
  exprev widget FILE            HTML card for inline chat widgets (Claude's show_widget): the drawing,
                                click opens the note in Obsidian
  exprev html   FILE [-o OUT]   standalone HTML preview page (any app or browser)
  exprev link   FILE [LABEL]    Markdown link that opens the note in Obsidian
  exprev png    FILE [-o OUT]   full-fidelity PNG rendered by Obsidian's Excalidraw plugin, embedded
                                images included (needs Obsidian running and the Obsidian CLI)

FILE is .excalidraw or .excalidraw.md (plain or compressed-json), absolute or relative to the
current directory. Link scheme: --scheme obsidian (default, plain obsidian:// links) or a scheme
claimed by the macOS link handler in this repo (oblink, or ircs for the Claude desktop app, which
does not open obsidian:// links). Set a default with EXPREV_SCHEME.
"""
import argparse, html, json, math, os, re, shutil, subprocess, sys, urllib.parse
from pathlib import Path

# ---------- vaults and links ----------

def obsidian_config():
    home = Path.home()
    for p in (home / "Library/Application Support/obsidian/obsidian.json",
              home / ".config/obsidian/obsidian.json",
              Path(os.environ.get("APPDATA", home / "AppData/Roaming")) / "obsidian/obsidian.json"):
        if p.exists():
            return json.loads(p.read_text())
    return {}

def locate(path):
    """Return (vault_name, vault_relative_path) for a file inside a known Obsidian vault."""
    p = os.path.realpath(path)
    vaults = {os.path.realpath(v["path"]): os.path.basename(v["path"])
              for v in obsidian_config().get("vaults", {}).values()}
    for root, name in sorted(vaults.items(), key=lambda x: -len(x[0])):
        if p.startswith(root + os.sep):
            return name, os.path.relpath(p, root)
    return None, p

def note_url(path, scheme=None):
    scheme = scheme or os.environ.get("EXPREV_SCHEME", "obsidian")
    vault, rel = locate(path)
    if vault is None:
        return "file://" + urllib.parse.quote(rel)
    if scheme == "obsidian":
        return "obsidian://open?" + urllib.parse.urlencode({"vault": vault, "file": rel}, quote_via=urllib.parse.quote)
    return f"{scheme}://obsidian/{urllib.parse.quote(vault)}/{urllib.parse.quote(rel)}"

def title_of(path):
    return os.path.basename(path).removesuffix(".md").removesuffix(".excalidraw")

# ---------- scene loading ----------

def load_elements(path):
    s = Path(path).read_text()
    if path.endswith(".md"):
        m = re.search(r"```json\n(.*?)\n```", s, re.S)
        if m:
            s = m.group(1)
        else:
            m = re.search(r"```compressed-json\n(.*?)\n```", s, re.S)
            if not m:
                sys.exit(f"exprev: no drawing data in {path}")
            import lzstring
            s = lzstring.LZString().decompressFromBase64(re.sub(r"\s", "", m.group(1)))
    return [e for e in json.loads(s)["elements"] if not e.get("isDeleted")]

# ---------- SVG ----------

def n(v):
    return f"{v:.0f}" if abs(v - round(v)) < .05 else f"{v:.1f}"

def color(c, none="none"):
    return none if not c or c == "transparent" else c

def to_svg(els, background="#fff"):
    xs, ys = [], []
    for e in els:
        if e["type"] in ("line", "arrow", "freedraw"):
            for px, py in e.get("points", []):
                xs.append(e["x"] + px); ys.append(e["y"] + py)
        else:
            xs += [e["x"], e["x"] + e.get("width", 0)]; ys += [e["y"], e["y"] + e.get("height", 0)]
    if not xs:
        sys.exit("exprev: empty drawing")
    arrow_colors = sorted({color(e.get("strokeColor"), "#1e1e1e") for e in els if e["type"] == "arrow"})
    pad = 20
    x0, y0 = min(xs) - pad, min(ys) - pad
    w, h = max(xs) + pad - x0, max(ys) + pad - y0
    out = [f'<svg viewBox="{n(x0)} {n(y0)} {n(w)} {n(h)}" width="100%" xmlns="http://www.w3.org/2000/svg" '
           f'style="display:block;background:{background};font-family:Virgil,\'Comic Sans MS\',cursive">',
           '<defs>' + "".join(
               f'<marker id="ah{i}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
               f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10" fill="none" stroke="{c}" stroke-width="1.5"/></marker>'
               for i, c in enumerate(arrow_colors)) + '</defs>']
    for e in els:
        t = e["type"]; sc = color(e.get("strokeColor"), "#1e1e1e"); bg = color(e.get("backgroundColor"))
        sw = e.get("strokeWidth", 1); op = e.get("opacity", 100)
        st = f'stroke="{sc}" stroke-width="{n(sw)}" fill="{bg}"' + (f' opacity="{op/100:.2f}"' if op < 100 else "")
        if e.get("strokeStyle") == "dashed": st += ' stroke-dasharray="8 6"'
        if e.get("strokeStyle") == "dotted": st += ' stroke-dasharray="2 5"'
        x, y, W, H = e["x"], e["y"], e.get("width", 0), e.get("height", 0)
        rot = f' transform="rotate({math.degrees(e["angle"]):.1f} {n(x+W/2)} {n(y+H/2)})"' if e.get("angle") else ""
        if t in ("rectangle", "frame", "magicframe", "embeddable", "iframe"):
            rx = min(min(W, H) * .2, 32) if e.get("roundness") else 0
            out.append(f'<rect x="{n(x)}" y="{n(y)}" width="{n(W)}" height="{n(H)}" rx="{n(rx)}" {st}{rot}/>')
        elif t == "ellipse":
            out.append(f'<ellipse cx="{n(x+W/2)}" cy="{n(y+H/2)}" rx="{n(W/2)}" ry="{n(H/2)}" {st}{rot}/>')
        elif t == "diamond":
            out.append(f'<path d="M{n(x+W/2)} {n(y)}L{n(x+W)} {n(y+H/2)}L{n(x+W/2)} {n(y+H)}L{n(x)} {n(y+H/2)}Z" {st}{rot}/>')
        elif t in ("line", "arrow", "freedraw"):
            pts = " ".join(f"{x+px:.0f},{y+py:.0f}" for px, py in e.get("points", []))
            mk = ""
            if t == "arrow":
                ai = arrow_colors.index(sc)
                if e.get("endArrowhead"): mk += f' marker-end="url(#ah{ai})"'
                if e.get("startArrowhead"): mk += f' marker-start="url(#ah{ai})"'
            fill = bg if t == "line" else "none"
            out.append(f'<polyline points="{pts}" stroke="{sc}" stroke-width="{n(sw)}" fill="{fill}" '
                       f'stroke-linecap="round" stroke-linejoin="round"{mk}/>')
        elif t == "image":
            out.append(f'<rect x="{n(x)}" y="{n(y)}" width="{n(W)}" height="{n(H)}" fill="#e9ecef" stroke="#adb5bd"{rot}/>')
        elif t == "text":
            fs = e.get("fontSize", 20); lh = fs * e.get("lineHeight", 1.25)
            lines = (e.get("text") or e.get("originalText") or "").split("\n")
            anchor, tx = {"center": ("middle", x + W/2), "right": ("end", x + W)}.get(e.get("textAlign"), ("start", x))
            body = html.escape(lines[0]) if len(lines) == 1 else "".join(
                f'<tspan x="{n(tx)}" dy="{n(lh if i else 0)}">{html.escape(l)}</tspan>' for i, l in enumerate(lines))
            out.append(f'<text x="{n(tx)}" y="{n(y + lh*.8)}" font-size="{n(fs)}" fill="{sc}" text-anchor="{anchor}"{rot}>{body}</text>')
    out.append("</svg>")
    return "".join(out)

# ---------- outputs ----------

def card(path, scheme):
    name = html.escape(title_of(path)); url = note_url(path, scheme)
    return (f'<h2 class="sr-only">Preview of the {name} drawing; click to open it in Obsidian.</h2>'
            '<div id="card" role="link" tabindex="0" style="cursor:pointer;border:0.5px solid var(--border,#ddd);'
            'border-radius:12px;overflow:hidden">' + to_svg(load_elements(path)) +
            '<div style="display:flex;align-items:center;gap:8px;padding:10px 14px;font-size:13px;'
            'color:var(--text-secondary,#666);border-top:0.5px solid var(--border,#ddd)">'
            f'<i class="ti ti-external-link" aria-hidden="true"></i>{name} · open in Obsidian</div></div>'
            f"<script>const u={json.dumps(url)};const go=()=>{{try{{openLink(u)}}catch(e){{window.open(u,'_blank')}}}};"
            "const c=document.getElementById('card');c.onclick=go;c.onkeydown=e=>{if(e.key==='Enter')go()};</script>")

def page(path, scheme):
    name = html.escape(title_of(path)); url = html.escape(note_url(path, scheme))
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
            f"<title>{name}</title><body style='margin:0;padding:24px;background:#f4f4f2;font:14px system-ui'>"
            f"<a href='{url}' style='display:block;max-width:1100px;margin:auto;background:#fff;border-radius:12px;"
            f"overflow:hidden;box-shadow:0 1px 3px #0002;color:#555;text-decoration:none'>{to_svg(load_elements(path))}"
            f"<div style='padding:10px 14px'>{name} · open in Obsidian</div></a>")

def png(path, out, max_size=1600):
    vault, rel = locate(path)
    if vault is None:
        sys.exit("exprev png: the file must be inside an Obsidian vault")
    out = os.path.abspath(out or re.sub(r"(\.excalidraw)?(\.md)?$", "", path) + ".png")
    js = ('await null; const ea=app.plugins.plugins["obsidian-excalidraw-plugin"].ea; ea.reset();'
          f'const b=await ea.createPNG({json.dumps(rel)},1); const buf=Buffer.from(await b.arrayBuffer());'
          f'require("fs").writeFileSync({json.dumps(out)},buf); return buf.length')
    r = subprocess.run(["obsidian", f"vault={vault}", "eval", f"code={js}"], capture_output=True, text=True, timeout=120)
    if "=>" not in r.stdout:
        sys.exit(f"exprev png: render failed: {(r.stdout + r.stderr).strip()}")
    if max_size and shutil.which("sips"):
        subprocess.run(["sips", "-Z", str(max_size), out], capture_output=True)
    return out

def main():
    ap = argparse.ArgumentParser(prog="exprev", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["svg", "widget", "html", "link", "png"])
    ap.add_argument("file")
    ap.add_argument("label", nargs="?")
    ap.add_argument("-o", "--out")
    ap.add_argument("--max-size", type=int, default=1600, help="png: longest side in pixels (macOS sips; 0 keeps full size)")
    ap.add_argument("--scheme", help="obsidian (default), oblink or ircs; default from EXPREV_SCHEME")
    a = ap.parse_args()
    f = a.file
    if not os.path.isfile(f):
        sys.exit(f"exprev: no such file: {f}")
    if a.command == "svg":
        print(to_svg(load_elements(f)))
    elif a.command == "widget":
        print(card(f, a.scheme))
    elif a.command == "html":
        out = a.out or re.sub(r"(\.excalidraw)?(\.md)?$", "", f) + ".preview.html"
        Path(out).write_text(page(f, a.scheme)); print(os.path.abspath(out))
    elif a.command == "link":
        print(f"[{a.label or title_of(f)}]({note_url(f, a.scheme)})")
    elif a.command == "png":
        print(png(f, a.out, a.max_size))

if __name__ == "__main__":
    main()
