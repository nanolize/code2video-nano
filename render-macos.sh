#!/usr/bin/env bash
# Render any version on macOS: bash render-macos.sh lantern-pavilion/with-skill
# The published sources stay untouched: a copy is adapted (Metal, OpenGL 4.1, fonts, GNU tools) and rendered.
# Needs Google Chrome or Chromium, and: brew install ffmpeg node libomp cairo
# Blender projects need Blender 4.5 LTS; point BLENDER at its binary if it is not in /Applications.
set -euo pipefail

root="$(cd "$(dirname "$0")" && pwd)"
[ "$(uname)" = Darwin ] || { echo "macOS only; run the version's own render.sh instead" >&2; exit 1; }
version="${1:-}"; version="${version%/}"
[ -n "$version" ] && [ -f "$root/$version/render.sh" ] || { echo "usage: bash render-macos.sh <project>/<version>" >&2; exit 1; }
for tool in ffmpeg ffprobe node npm python3; do
  command -v "$tool" >/dev/null || { echo "$tool not found; see the header of this script" >&2; exit 1; }
done
if grep -rqE 'local_size_x|compute_shader|glCopyImageSubData' "$root/$version"; then
  echo "$version needs OpenGL 4.3; macOS stops at 4.1" >&2; exit 1
fi

cache="${C2V_CACHE:-$HOME/Library/Caches/code2video-nano}"
mkdir -p "$cache/bin" "$cache/work"

if [ ! -f "$cache/python.ok" ]; then
  "${PYTHON:-python3}" -m venv "$cache/env"
  "$cache/env/bin/pip" install -q --disable-pip-version-check \
    numpy==2.5.5 scipy==1.18.1 pillow==13.0.0 moderngl==5.13.0 glcontext==3.2.0 shapely==2.2.0 mapbox_earcut==2.1.0
  touch "$cache/python.ok"
fi
[ -d "$cache/node_modules/playwright" ] || npm install --silent --no-fund --no-audit --prefix "$cache" three@0.185.1 playwright@1.66.1

font(){ # directory, sha256, url
  [ -d "$cache/fonts/$1" ] && return
  local tmp; tmp="$(mktemp -d)"
  curl -fsSL "$3" -o "$tmp/archive"
  echo "$2  $tmp/archive" | shasum -a 256 -c - >/dev/null
  mkdir "$tmp/files"; tar -xf "$tmp/archive" -C "$tmp/files"
  mkdir -p "$tmp/fonts" "$cache/fonts/${1%/*}"
  find "$tmp/files" -type f \( -name '*.ttf' -o -name '*.otf' \) -exec cp {} "$tmp/fonts" \;
  mv "$tmp/fonts" "$cache/fonts/$1"; rm -rf "$tmp"
}
font truetype/liberation 7191c669bf38899f73a2094ed00f7b800553364f90e2637010a69c0e268f25d0 \
  https://github.com/liberationfonts/liberation-fonts/files/7261482/liberation-fonts-ttf-2.1.5.tar.gz
font truetype/narrow 8879d89b5ff7b506c9fc28efc31a5c0b954bbe9333e66e5283d27d20a8519ea3 \
  https://github.com/liberationfonts/liberation-sans-narrow/files/2579431/liberation-narrow-fonts-ttf-1.07.6.tar.gz
cp -n "$cache/fonts/truetype/narrow/"*.ttf "$cache/fonts/truetype/liberation/" 2>/dev/null || true
font truetype/dejavu 7576310b219e04159d35ff61dd4a4ec4cdba4f35c00e002a136f00e96a908b0a \
  https://downloads.sourceforge.net/dejavu/dejavu-fonts-ttf-2.37.zip
font opentype/urw-base35 e0d9b7f11885fdfdc4987f06b2aa0565ad2a4af52b22e5ebf79e1a98abd0ae2f \
  https://github.com/ArtifexSoftware/urw-base35-fonts/archive/refs/tags/20200910.tar.gz

chrome="${CHROMIUM_EXEC:-}"
for app in "Google Chrome" Chromium "Microsoft Edge"; do
  [ -n "$chrome" ] || { [ -x "/Applications/$app.app/Contents/MacOS/$app" ] && chrome="/Applications/$app.app/Contents/MacOS/$app"; } || true
done
printf '#!/bin/bash\nexec "%s" "$@"\n' "${chrome:-/usr/bin/false}" > "$cache/bin/chromium"
cp "$cache/bin/chromium" "$cache/bin/msedge"

# Apple clang needs -Xpreprocessor for OpenMP and, unlike GCC, has no constexpr round().
echo 'constexpr int round(int x) { return x; }' > "$cache/round.h"
cat > "$cache/bin/g++" <<EOS
#!/bin/bash
args=()
for a in "\$@"; do
  if [ "\$a" = -fopenmp ]; then
    omp="\$(brew --prefix libomp)"; args+=(-Xpreprocessor -fopenmp "-I\$omp/include" "-L\$omp/lib" -lomp)
  else args+=("\$a"); fi
done
exec xcrun clang++ -include "$cache/round.h" "\${args[@]}"
EOS
chmod +x "$cache/bin/"*

if grep -rqi --include='*.sh' blender "$root/$version"; then
  for b in "${BLENDER:-}" /Applications/Blender.app/Contents/MacOS/Blender; do
    case "$([ -x "$b" ] && "$b" --version 2>/dev/null | head -1)" in "Blender 4.5"*) found="$b"; break;; esac
  done
  [ -n "${found:-}" ] || { echo "Blender 4.5 LTS not found: https://download.blender.org/release/Blender4.5/ then set BLENDER" >&2; exit 1; }
  # A .blend file does not store the GPU preference: without the flag, reopening one renders on the CPU.
  cat > "$cache/bin/blender" <<EOS
#!/bin/bash
case " \$* " in *".blend "*) exec "$found" "\$@" -- --cycles-device METAL;; esac
exec "$found" "\$@"
EOS
  chmod +x "$cache/bin/blender"; export BLENDER="$cache/bin/blender"
fi

work="$cache/work/${version//\//_}"
rm -rf "$work"; cp -R "$root/$version" "$work"; rm -rf "$work/out"
ln -sfn "$cache/env" "$work/env"; ln -sfn "$cache/env" "$work/venv"
# mech-arena/no-skill expects fonts that the repository does not ship; its own fallback is Liberation Sans
mkdir -p "$work/assets"; ln -sfn "$cache/fonts/truetype/liberation" "$work/assets/fonts"
touch "$work/CONVENTIONS.md" # hashed by wandering-earth-elevator/no-skill, also missing from the repository
find "$work" -type f \( -name '*.py' -o -name '*.sh' -o -name '*.glsl' -o -name '*.frag' -o -name '*.vert' -o -name '*js' \) -exec sed -i '' -E \
  -e "s/backend='egl',?//" \
  -e 's/(require=|#version )4[3-9]0/\1410/g' \
  -e 's/--use-angle=(vulkan|swiftshader)/--use-angle=metal/g' \
  -e "s/='CUDA'/='METAL'/g" \
  -e "s#/usr/share/fonts#$cache/fonts#g" \
  -e "s#/dev/shm#$cache/work#g" \
  -e "s#libcairo\.so\.2#$(brew --prefix)/lib/libcairo.2.dylib#" \
  -e 's/stat -c ?%s/stat -f%z/' \
  -e 's/nproc\)/sysctl -n hw.ncpu)/' {} +

export LC_ALL=en_US.UTF-8 # a decimal comma breaks printf in some scripts
export PATH="$cache/bin:$cache/env/bin:$PATH" PY="$cache/env/bin/python"
export NODE_PATH="$cache/node_modules" THREE_DIR="$cache/node_modules/three" CHROMIUM_EXEC="$cache/bin/chromium"
bash "$work/render.sh"
mkdir -p "$root/$version/out"
cp -R "$work/out/." "$root/$version/out/"
rm -rf "$work"
ls -lh "$root/$version/out/final.mp4"
