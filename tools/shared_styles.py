#!/usr/bin/env python3
"""Point a kansas.design page at the shared design-system stylesheet.

Usage: python3 tools/shared_styles.py index.html      (rewrites the file in place)
   or: from shared_styles import apply_shared_styles   (sync_site.py does this)

What it does, every time, so a fresh sync from the board artifact keeps it:
- adds the DM Sans preload and https://kansas.design/ds/kansas-design.css
  before the page's own <style>, so the page's own rules still win, and
- strips the page's inline copies of the shared tokens (--bg, --primary,
  --radius, --font ...) out of its :root blocks, so the shared values apply.
  Tokens only this page uses (the comps board's --fee*, say) stay inline.
- swaps the job board's hard-coded footer colors for the --foot-* tokens.
Safe to run twice.
"""
import re, sys

CSS_URL = "https://kansas.design/ds/kansas-design.css"
FONT_URL = "https://kansas.design/ds/DMSans-latin-wght.woff2"
HEAD = ('<link rel="preload" href="%s" as="font" type="font/woff2" crossorigin>\n'
        '<link rel="stylesheet" href="%s">\n') % (FONT_URL, CSS_URL)

# Every variable the shared stylesheet defines. Keep in step with kansas-design.css.
SHARED = set("""
bg card muted fg muted-fg border primary primary-fg secondary secondary-fg accent accent-fg ring
destructive spark overlay ku-gray foot-fg foot-hi foot-dim
b-gd-bg b-gd-fg b-gd-bd b-ux-bg b-ux-fg b-ux-bd b-rose-bg b-rose-fg b-rose-bd
b-violet-bg b-violet-fg b-violet-bd b-green-bg b-green-fg b-green-bd b-amber-bg b-amber-fg b-amber-bd
ok-bg ok-fg ok-bd q-bg q-fg q-bd grp-bg grp-fg grp-bd no-bg no-fg no-bd
space-1 space-2 space-3 space-4 space-6 space-10 space-12 space-20 content-max
radius-sm radius radius-full shadow-sm shadow-md shadow-tile shadow-lg duration-fast font-sans font
""".split())

# The job board wrote its footer colors as literals; use the tokens like the other sites.
FOOTER_FIXES = [
    ("footer{border-top:1px solid var(--border);background:var(--ku-gray);color:#A6A6A6}",
     "footer{border-top:1px solid var(--border);background:var(--ku-gray);color:var(--foot-fg)}"),
    (".foot-brand{display:flex;align-items:center;gap:.5rem;color:#fff;", ".foot-brand{display:flex;align-items:center;gap:.5rem;color:var(--foot-hi);"),
    (".foot-grid p{font-size:.875rem;margin:0;color:#BDBDBD;", ".foot-grid p{font-size:.875rem;margin:0;color:var(--foot-fg);"),
    ("font-weight:600;color:#fff;text-transform:uppercase", "font-weight:600;color:var(--foot-hi);text-transform:uppercase"),
    (".foot-grid a{text-decoration:none;color:#BDBDBD;", ".foot-grid a{text-decoration:none;color:var(--foot-fg);"),
    (".foot-grid a:hover{color:#fff}", ".foot-grid a:hover{color:var(--foot-hi)}"),
]

_DECL = re.compile(r'\s*--([a-zA-Z0-9-]+)\s*:[^;{}]*;?')


def _strip_root_block(m):
    sel, body = m.group(1), m.group(2)

    def drop(d):
        return "" if d.group(1) in SHARED else d.group(0)

    body = _DECL.sub(drop, body).strip()
    body = re.sub(r'^;+|;{2,}', lambda x: "" if x.start() == 0 else ";", body)
    return "%s{%s}" % (sel, body)


def _fix_style(css):
    css = re.sub(r'(:root[^{}]*)\{([^{}]*)\}', _strip_root_block, css)
    for a, b in FOOTER_FIXES:
        css = css.replace(a, b)
    return css


def apply_shared_styles(page):
    page = re.sub(r'(<style[^>]*>)(.*?)(</style>)',
                  lambda m: m.group(1) + _fix_style(m.group(2)) + m.group(3),
                  page, flags=re.S)
    if CSS_URL not in page:
        i = page.lower().find("<style")
        if i == -1:
            i = page.lower().find("</head>")
        if i == -1:
            raise SystemExit("no <style> or </head> found; not adding the shared stylesheet")
        page = page[:i] + HEAD + page[i:]
    return page


if __name__ == "__main__":
    for path in sys.argv[1:]:
        s = open(path, encoding="utf-8").read()
        t = apply_shared_styles(s)
        if t != s:
            open(path, "w", encoding="utf-8").write(t)
            print("updated", path)
        else:
            print("unchanged", path)
