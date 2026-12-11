#!/usr/bin/env python3
"""Turn <scheme>://obsidian/<vault>/<note path> into obsidian://open and open it. Called by Obsidian Link.app."""
import os, subprocess, sys, urllib.parse
u = urllib.parse.urlsplit(sys.argv[1])
vault, _, rel = u.path.lstrip("/").partition("/")
vault = urllib.parse.unquote(vault) or None
q = {"vault": vault, "file": urllib.parse.unquote(rel)} if rel else {"vault": vault}
url = "obsidian://open?" + urllib.parse.urlencode({k: v for k, v in q.items() if v}, quote_via=urllib.parse.quote)
if os.environ.get("EXPREV_DRY_RUN"):
    print(url)
else:
    subprocess.run(["/usr/bin/open", url])
