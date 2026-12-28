#!/bin/bash
# Builds dist/<Name>-Setup.exe (the name people see, without spaces) for 64-bit Windows 10 and 11, on a Mac or Linux. usage: ./build.sh Keel|Sunfold
# Needs: Gradle, NSIS (makensis), Python with pip and lief (PYTHON=...). Downloads are kept in CACHE and checked against fetch.txt.
# The result is not signed, so Windows SmartScreen warns before the first start.
set -euo pipefail
cd "$(dirname "$0")"
export LC_ALL=en_US.UTF-8     # makensis crashes on a Mac without one
app=$1; lower=$(echo "$app" | tr A-Z a-z); version=0.2.0
cache=${CACHE:-$PWD/cache}; python=${PYTHON:-python3}; root=$(cd ../.. && pwd)
mkdir -p "$cache" dist
# $app is the id that never changes; $name is what people see (apps/design/names.json).
title=$("$python" -c 'import json,sys; print(json.load(open("../design/names.json"))[sys.argv[1]])' "$lower")
setup=dist/${title// /}-Setup.exe
while read -r sum name url; do
  if [ ! -f "$cache/$name" ]; then
    if [ "$url" = pypi ]; then p=${name%%-*}; v=${name#*-}; v=${v%%-*}
      "$python" -m pip download -q --no-deps --only-binary=:all: --platform win_amd64 --python-version 3.12 -d "$cache" "$p==$v"
    else curl -fsSL -o "$cache/$name" "$url"; fi
  fi
  echo "$sum  $cache/$name" | shasum -a 256 -c - >/dev/null || { echo "$name does not match its checksum"; exit 1; }
done < fetch.txt

work=$(mktemp -d); stage=$work/$app; mkdir -p "$stage/app" "$stage/engine"
(cd ../compose && gradle -q -Pwindows ":$lower:collect")
cp ../compose/"$lower"/build/collect/*.jar "$stage/app/"
unzip -q "$cache/jre.zip" -d "$work/jre"; mv "$work"/jre/* "$stage/runtime"

# The launcher that Java's own packaging tool puts in front of an app
unzip -q "$cache/jdk.zip" '*/jmods/jdk.jpackage.jmod' -d "$work/jdk"
tail -c +5 "$work"/jdk/*/jmods/jdk.jpackage.jmod > "$work/jpackage.zip"
unzip -q -j "$work/jpackage.zip" classes/jdk/jpackage/internal/resources/jpackageapplauncherw.exe -d "$work"
"$python" brand.py "$work/jpackageapplauncherw.exe" "../compose/$lower/resources/icon.ico" "$stage/$title.exe" "$title" "$version"
{
  echo "[Application]"
  for jar in "$stage"/app/*.jar; do echo "app.classpath=\$APPDIR\\$(basename "$jar")"; done
  echo "app.mainclass=$lower.MainKt"
  echo
  echo "[JavaOptions]"
  echo "java-options=-Dengine.home=\$ROOTDIR\\engine"
  echo "java-options=-Xmx700m"
} | sed $'s/$/\r/' > "$stage/app/$title.cfg"

# The engine: Python for Windows, its libraries and the project's own code. Video file support is left out because only the camera is read.
engine=$stage/engine
unzip -q "$cache/python-3.12.10-embed-amd64.zip" -d "$engine"
printf 'python312.zip\r\n.\r\nlib\r\n' > "$engine/python312._pth"
while read -r _ name _; do
  case $name in *.whl) unzip -q -o "$cache/$name" -d "$engine/lib" -x 'cv2/opencv_videoio_ffmpeg*.dll' 2>/dev/null || [ $? = 11 ];; esac
done < fetch.txt
cp "$stage"/runtime/bin/msvcp140*.dll "$stage"/runtime/bin/vcruntime140*.dll "$engine/"
(cd "$root" && { find common src yoga -name '*.py' -not -path '*/tests/*' -not -path '*/ui/*'; find yoga config -name '*.yaml'; echo models/pose_landmarker_lite.task; echo apps/engine/host.py; echo apps/engine/offline.py; echo apps/engine/desk_report.py; } | tar cf - -T -) | tar xf - -C "$engine"
"$python" check.py "$stage"

makensis -V2 -INPUTCHARSET UTF8 "-DID=$app" "-DAPP=$title" "-DVERSION=$version" "-DSTAGE=$stage" "-DOUT=$PWD/$setup" "-DICON=$PWD/../compose/$lower/resources/icon.ico" installer.nsi
echo "built $setup ($(du -h "$setup" | cut -f1)) from $stage ($(du -sh "$stage" | cut -f1))"
