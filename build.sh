#!/bin/sh
# Builds "Agent Toolbox.app" next to this script.
set -e
cd "$(dirname "$0")"
python3 -B scan.py --check
APP="Agent Toolbox.app/Contents"
mkdir -p "$APP/MacOS" "$APP/Resources"
# universal: Apple Silicon and Intel
T=$(mktemp -d)
for arch in arm64 x86_64; do swiftc -O -target $arch-apple-macos11 app.swift -o "$T/$arch"; done
lipo -create "$T/arm64" "$T/x86_64" -output "$APP/MacOS/AgentToolbox"
rm -r "$T"
cp scan.py template.html AppIcon.icns "$APP/Resources/"
cat > "$APP/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>AgentToolbox</string>
<key>CFBundleIdentifier</key><string>local.agent-toolbox</string>
<key>CFBundleName</key><string>Agent Toolbox</string>
<key>CFBundleIconFile</key><string>AppIcon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
P
codesign --force -s - "Agent Toolbox.app"
echo "OK : $PWD/Agent Toolbox.app"
# zip for a GitHub release; ditto keeps the bundle's signature and attributes
if [ "$1" = "--zip" ]; then
  mkdir -p dist
  rm -f dist/Agent-Toolbox.zip
  ditto -c -k --keepParent "Agent Toolbox.app" dist/Agent-Toolbox.zip
  echo "OK : $PWD/dist/Agent-Toolbox.zip"
fi
