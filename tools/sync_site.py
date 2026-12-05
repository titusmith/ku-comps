#!/usr/bin/env python3
"""Make the public GitHub Pages copy from the board artifact's HTML.

Usage: python3 tools/sync_site.py <artifact.html> [index.html]

Copies the page as-is, except that:
- listings in the Suggested queue, the Watch list or dismissed are removed, and
- instructor-only fields (scout_notes, proposed) are stripped,
so the students' copy only has published entries. The editing tools only
appear on claude.ai for the owner, so they never show on GitHub Pages.
"""
import json, re, sys

PRIVATE = ("scout_notes", "proposed")

src = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else "index.html"
s = open(src, encoding="utf-8").read()

# Some ways of saving the board wrap the page in a second page skeleton. Keep only
# the board's own document: from its last <!doctype ...> before the data block to
# the </html> that follows its app script.
_app_m = re.search(r'<script id="app">.*?</script>', s, re.S)
_app_src = _app_m.group(0) if _app_m else None
_low = s.lower()
_d = s.find('id="board-data"')
if _d != -1:
    _start = _low.rfind("<!doctype html", 0, _d)
    if _start > 0:
        s = s[_start:]
        _low = s.lower()
    # The app script writes its own closing tags as "<\/script>" and contains a
    # literal "</html>" in a string, so find where the script really ends (its
    # first unescaped </script>) and only look for </html> after that.
    _app = s.find('<script id="app">')
    _close = _low.find("</script>", _app) if _app != -1 else -1
    _end = _low.find("</html>", _close) if _close != -1 else -1
    if _end != -1:
        s = s[:_end + len("</html>")] + "\n"
m = re.search(r'(<script type="application/json" id="board-data">)(.*?)(</script>)', s, re.S)
if not m:
    sys.exit("board-data block not found; not syncing")
d = json.loads(m.group(2))
before = len(d.get("listings", []))
live = []
for l in d.get("listings", []):
    if l.get("status"):
        continue
    for k in PRIVATE:
        l.pop(k, None)
    live.append(l)
d["listings"] = live
body = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
page = s[:m.start(2)] + body + s[m.end(2):]

# "Submit a posting" button and form (public copy only). Turned on by setting
# submit_endpoint in tools/site_config.json.
import os
cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site_config.json")
try:
    _cfg = json.load(open(cfg_path, encoding="utf-8"))
except (FileNotFoundError, ValueError):
    _cfg = {}
endpoint = (_cfg.get("submit_endpoint") or "").strip()
if endpoint.startswith("https://") and "kd-fab" not in page:
    wpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "submit_widget.html")
    widget = (open(wpath, encoding="utf-8").read()
              .replace("{{BOARD}}", _cfg.get("board", "comps"))
              .replace("{{ENDPOINT}}", endpoint)
              .replace("{{EMAIL}}", _cfg.get("submit_email", "submit@kansas.design")))
    i = page.rfind("</body>")
    page = page[:i] + widget + "\n" + page[i:] if i != -1 else page + widget
# Shared kansas.design look: link the design-system stylesheet and drop the
# page's inline copies of its tokens (see tools/shared_styles.py).
from shared_styles import apply_shared_styles
page = apply_shared_styles(page)
# Safety check: never write a page whose app script was cut short.
if _app_src and _app_src not in page:
    sys.exit("app script would be truncated; not syncing")
try:
    old = open(out, encoding="utf-8").read()
except FileNotFoundError:
    old = None
if old == page:
    print("unchanged: %d published listings" % len(live))
else:
    open(out, "w", encoding="utf-8").write(page)
    print("updated: %d published listings (%d queue items left out)" % (len(live), before - len(live)))
