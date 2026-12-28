#!/bin/bash
# Builds dist/<display name>.app (names from ../design/names.json) with the engine inside. usage: ./build-mac.sh Keel|Sunfold [dmg]
# Signed for this Mac only. Giving it to others needs a Developer ID and notarisation.
set -euo pipefail
cd "$(dirname "$0")"
export DEVELOPER_DIR=${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}
app=$1; lower=$(echo "$app" | tr A-Z a-z); engine=../engine/dist/engine
name=$(plutil -extract "$lower" raw -o - ../design/names.json); bundle="dist/$name.app"
[ -d "$engine" ] || { echo "Build the engine first: pyinstaller apps/engine/engine.spec (see apps/README.md)"; exit 1; }
swift build -c release --product "$app"
out=$bundle/Contents
mkdir -p "$out/MacOS" "$out/Resources"
cp ".build/release/$app" "$out/MacOS/$app"
cp Resources/"$app"/* ../THIRD-PARTY-NOTICES.txt "$out/Resources/"
if [ "$app" = Sunfold ]; then
  cp ../design/onboarding.json "$out/Resources/"
  rm -f "$out"/Resources/concept-*
  if [ "${CONCEPT_ART:-1}" = 1 ]; then for n in welcome-v2 seated-v2 $(sed -n 's/.*"\(pose-[^"]*\)".*/\1/p' Sources/Sunfold/Drawings.swift); do cp "../../docs/design/instructor/web/$n.webp" "$out/Resources/concept-$n.webp"; done; fi
fi
rsync -a --delete "$engine/" "$out/Resources/engine/"
case $app in
  Keel) why="$name measures how you sit. The pictures stay on this Mac and are never saved." ;;
  Sunfold) why="$name checks your pose and times your holds. The pictures stay on this Mac and are never saved." ;;
esac
cat > "$out/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>$name</string>
<key>CFBundleDisplayName</key><string>$name</string>
<key>CFBundleExecutable</key><string>$app</string>
<key>CFBundleIdentifier</key><string>local.$lower.desktop</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>0.2.0</string>
<key>CFBundleVersion</key><string>2</string>
<key>CFBundleIconFile</key><string>AppIcon</string>
<key>LSMinimumSystemVersion</key><string>15.0</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSCameraUsageDescription</key><string>$why</string>
</dict></plist>
P
codesign --force --deep --sign - "$bundle" 2>/dev/null
echo "built $bundle ($(du -sh "$bundle" | cut -f1))"
if [ "${2:-}" = dmg ]; then
  stage=$(mktemp -d); cp -R "$bundle" "$stage/"; ln -s /Applications "$stage/Applications"
  image="dist/${name// /}.dmg"
  hdiutil create -quiet -ov -volname "$name" -srcfolder "$stage" -format UDZO "$image"
  echo "built $image ($(du -sh "$image" | cut -f1))"
fi
