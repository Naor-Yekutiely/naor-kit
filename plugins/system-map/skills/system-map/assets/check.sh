#!/usr/bin/env bash
# Layout check for a live-map page: walks every state and prints label collisions, clipped text, off-map items.
# Usage: check.sh <page.html> [shots-dir]   → prints "CHECK" followed by one line per problem (only "CHECK" = clean).
# With shots-dir, also saves screenshots of key states (high, full, live, first node, a flow step).
set -euo pipefail
page=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); here=$(cd "$(dirname "$0")" && pwd)
chrome=${CHROME:-}
for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" "$(command -v google-chrome || true)" "$(command -v chromium || true)" "$(command -v chromium-browser || true)"; do
  [ -z "$chrome" ] && [ -n "$c" ] && [ -x "$c" ] && chrome=$c
done
[ -z "$chrome" ] && { echo "No Chrome/Chromium found; set CHROME=/path/to/chrome" >&2; exit 2; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
run() { "$chrome" --headless=new --no-first-run --user-data-dir="$tmp/prof" "$@" 2>/dev/null; }
python3 -c "import sys; s=open(sys.argv[1]).read(); open(sys.argv[3],'w').write(s+'\n<script>'+open(sys.argv[2]).read()+'</script>')" "$page" "$here/check.js" "$tmp/chk.html"
run --virtual-time-budget=5000 --dump-dom "file://$tmp/chk.html" | python3 -c "import sys,html,re; d=sys.stdin.read(); m=re.search(r'<pre id=\"chk\">(.*?)</pre>',d,re.S); print(html.unescape(m.group(1)) if m else 'NO OUTPUT: the page threw before the check ran (open it in a browser and read the console)')"
if [ $# -ge 2 ]; then
  mkdir -p "$2"
  python3 -c "import sys; s=open(sys.argv[1]).read(); open(sys.argv[3],'w').write(s+'\n<script>'+open(sys.argv[2]).read()+'</script>')" "$page" "$here/shots.js" "$tmp/shot.html"
  for h in high full live node flow deploy; do run --window-size=1600,1250 --virtual-time-budget=3000 --screenshot="$(cd "$2" && pwd)/shot-$h.png" "file://$tmp/shot.html#$h"; done
  echo "screenshots in $2"
fi
