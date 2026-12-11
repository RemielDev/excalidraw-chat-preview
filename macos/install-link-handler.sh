#!/bin/bash
# Builds ~/Applications/Obsidian Link.app, a hidden helper that opens oblink:// links in Obsidian.
#   --claim-ircs  also handle ircs:// links. The Claude desktop app opens ircs:// links from chat but not
#                 obsidian:// or custom schemes. Skip it if you use an IRC client.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/Library/Application Support/exprev"; APP="$HOME/Applications/Obsidian Link.app"
mkdir -p "$DEST" "$HOME/Applications"
cp "$HERE/open-note.py" "$DEST/open-note.py"
SCHEMES=(oblink); [[ "${1:-}" == "--claim-ircs" ]] && SCHEMES+=(ircs)
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
cat > "$TMP/h.applescript" <<AS
on open location u
	do shell script "/usr/bin/python3 " & quoted form of "$DEST/open-note.py" & " " & quoted form of u
end open location
AS
rm -rf "$APP"; osacompile -o "$APP" "$TMP/h.applescript"
P="$APP/Contents/Info.plist"; PB=/usr/libexec/PlistBuddy
$PB -c "Set :CFBundleIdentifier dev.exprev.oblink" "$P" 2>/dev/null || $PB -c "Add :CFBundleIdentifier string dev.exprev.oblink" "$P"
$PB -c "Add :LSUIElement bool true" "$P"
$PB -c "Add :CFBundleURLTypes array" -c "Add :CFBundleURLTypes:0 dict" -c "Add :CFBundleURLTypes:0:CFBundleURLName string 'Obsidian Link'" -c "Add :CFBundleURLTypes:0:CFBundleURLSchemes array" "$P"
for i in "${!SCHEMES[@]}"; do $PB -c "Add :CFBundleURLTypes:0:CFBundleURLSchemes:$i string ${SCHEMES[$i]}" "$P"; done
codesign --force -s - "$APP" 2>/dev/null
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$APP"
cat > "$TMP/set.swift" <<SW
import CoreServices
for s in CommandLine.arguments.dropFirst() { LSSetDefaultHandlerForURLScheme(s as CFString, "dev.exprev.oblink" as CFString) }
SW
swift "$TMP/set.swift" "${SCHEMES[@]}"
echo "Installed $APP for: ${SCHEMES[*]}"
