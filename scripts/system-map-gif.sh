#!/usr/bin/env bash
# Rebuild the README GIF of system-map: the example page in Full detail with "Everything live" on.
# Usage: scripts/system-map-gif.sh [page.html] [out.gif]
#   defaults: the bundled Acme example -> docs/system-map/map.gif
# Needs Chrome or Chromium (set CHROME=/path if not found), python3 and ffmpeg.
#
# Every arrow's packet loops every 1400 ms and so does the live dot, so one cycle (35 frames at 25 fps) loops
# without a seam. Each frame loads the page with its clock frozen at that frame's time, so frames are exact.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
page=${1:-$root/plugins/system-map/skills/system-map/assets/example-acme.html}
out=${2:-$root/docs/system-map/map.gif}
frames=35 ms=40 jobs=4

chrome=${CHROME:-}
for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" "$(command -v google-chrome || true)" "$(command -v chromium || true)" "$(command -v chromium-browser || true)"; do
  [ -z "$chrome" ] && [ -n "$c" ] && [ -x "$c" ] && chrome=$c
done
[ -z "$chrome" ] && { echo "No Chrome/Chromium found; set CHROME=/path/to/chrome" >&2; exit 2; }
command -v ffmpeg >/dev/null || { echo "ffmpeg not found" >&2; exit 2; }

tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/frames"
cat > "$tmp/freeze.js" <<'EOF'
// Freeze the clock at #<ms>, then show Full detail + Everything live.
(() => {
  const T = +location.hash.slice(1) || 0;
  window.__T = 0;
  performance.now = () => window.__T;
  window.requestAnimationFrame = cb => setTimeout(() => cb(window.__T), 16);
  setDetail(true); applyFilter('live'); introPanel();
  window.__T = T;
  // transitions (boxes fading in) end at once; looping animations (the live dot) pin to T
  document.getAnimations().forEach(a => { if (a instanceof CSSTransition) a.finish(); else { a.pause(); a.currentTime = T; } });
})();
EOF
python3 -c "import sys; s=open(sys.argv[1]).read(); open(sys.argv[3],'w').write(s+'\n<script>'+open(sys.argv[2]).read()+'</script>')" "$page" "$tmp/freeze.js" "$tmp/page.html"

shot() {
  local i=$1 prof="$tmp/prof$1"
  "$chrome" --headless=new --no-first-run --user-data-dir="$prof" --hide-scrollbars --window-size=1600,1300 \
    --virtual-time-budget=1500 --screenshot="$tmp/frames/f$(printf %03d "$i").png" "file://$tmp/page.html#$((i * ms))" 2>/dev/null
  rm -rf "$prof"
}
for ((i = 0; i < frames; i++)); do
  shot "$i" &
  if (( (i + 1) % jobs == 0 )); then wait; fi
done
wait
n=$(ls "$tmp/frames" | wc -l | tr -d ' ')
[ "$n" -eq "$frames" ] || { echo "only $n of $frames frames rendered" >&2; exit 1; }

# crop to the page content, 1200 px wide, 128 colours, only changed regions stored per frame
mkdir -p "$(dirname "$out")"
ffmpeg -loglevel error -y -framerate 25 -i "$tmp/frames/f%03d.png" \
  -vf "crop=1488:1256:56:8,scale=1200:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" \
  -loop 0 "$out"
echo "wrote $out ($(($(wc -c < "$out") / 1024)) KB)"
