"""Turn posts/*.md into /blog/ pages and put the newest posts at the top of the homepage.

A post starts with "title:", "date:" (YYYY-MM-DD), "image:" (a name from posts/images.json)
and "description:" lines, then a blank line, then simple
Markdown: ## headings, - lists, | tables |, **bold** and [links](/venues/...). Called by build_pages.py.
"""
import html
import json
import re
import shutil
from datetime import date

IMPORTANT = "Dates come from the listings on Find a Show and can change, so check with the venue before you travel."


def read_posts(root):
    out, images = [], json.loads((root / "posts" / "images.json").read_text(encoding="utf-8"))
    for f in sorted((root / "posts").glob("*.md")):
        head, _, body = f.read_text(encoding="utf-8").partition("\n\n")
        meta = dict(re.match(r"(\w+):\s*(.+)", ln).groups() for ln in head.splitlines() if ":" in ln)
        missing = {"title", "date", "description", "image"} - meta.keys()
        if missing or not re.fullmatch(r"[a-z0-9-]+", f.stem):
            raise SystemExit(f"{f.name}: missing {missing or 'a simple file name'}")
        if meta["image"] not in images:
            raise SystemExit(f"{f.name}: image must be one of {sorted(images)}")
        d = date.fromisoformat(meta["date"])
        out.append({**meta, "d": d, "slug": f.stem, "img": images[meta["image"]], "body": body.strip()})
    return sorted(out, key=lambda p: (p["d"], p["slug"]), reverse=True)


def nice(d):
    return f"{d.day} {d.strftime('%B %Y')}"


def inline(t, root):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)

    def link(m):
        text, u = m.groups()
        if u.startswith("/"):  # a venue's page goes when it has no shows, so only link to pages that exist
            return f'<a href="{u}">{text}</a>' if (root / u.split("#")[0].strip("/") / "index.html").exists() else text
        return f'<a href="{html.escape(u)}" rel="noopener">{text}</a>' if u.startswith("https://") else text
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t)


def render(md, root):
    out = []
    for block in re.split(r"\n\s*\n", md):
        lines = [x.strip() for x in block.strip().splitlines()]
        if not lines:
            continue
        if lines[0].startswith("## "):
            out.append(f"<h2>{inline(lines[0][3:], root)}</h2>")
            lines = lines[1:]
            if not lines:
                continue
        if all(x.startswith("- ") for x in lines):
            out.append("<ul>" + "".join(f"<li>{inline(x[2:], root)}</li>" for x in lines) + "</ul>")
        elif all(x.startswith("|") for x in lines):
            rows = [[c.strip() for c in x.strip("|").split("|")] for x in lines if not re.fullmatch(r"[|\s:-]+", x)]
            cell = lambda tag, r: "<tr>" + "".join(f"<{tag}>{inline(c, root)}</{tag}>" for c in r) + "</tr>"
            out.append("<div class=\"tw\"><table><thead>" + cell("th", rows[0]) + "</thead><tbody>" + "".join(cell("td", r) for r in rows[1:]) + "</tbody></table></div>")
        else:
            out.append(f"<p>{inline(' '.join(lines), root)}</p>")
    return "\n".join(out)


def figure(p):
    e, i = html.escape, p["img"]
    cap = f'<figcaption style="margin-top:6px;font-size:14px;color:var(--muted)">Photo: <a href="{e(i["source"])}" rel="noopener">{e(i["credit"])}</a> on Unsplash</figcaption>' if i["credit"] else ""
    return (f'<figure style="margin:0 0 26px;max-width:720px"><img src="/assets/blog/{p["image"]}.jpg" alt="{e(i["alt"])}" width="900" height="506" '
            f'style="display:block;width:100%;height:auto;border-radius:8px">{cap}</figure>')


def build(root, page, write, site):
    """Write the blog and return its sitemap entries. page() and write() come from build_pages."""
    posts = read_posts(root)
    shutil.rmtree(root / "blog", ignore_errors=True)
    e = html.escape
    item = lambda p: f'<li><a href="/blog/{p["slug"]}/">{e(p["title"])}</a><p>{e(p["description"])}</p><time datetime="{p["date"]}">{nice(p["d"])}</time></li>'
    for p in posts:
        more = "".join(item(q) for q in [q for q in posts if q is not p][:3])
        body = f"""<p class="crumbs"><a href="/">Home</a> / <a href="/blog/">Blog</a></p>
<article class="post"><h1>{e(p["title"])}</h1>
<p class="byline"><time datetime="{p["date"]}">{nice(p["d"])}</time></p>
{figure(p)}
{render(p["body"], root)}
<p class="note">{IMPORTANT}</p></article>
<div class="cta"><p>Search every show by date, type and place.</p><a class="btn" href="/">Search all shows</a></div>
{'<h2>More from the blog</h2><ul class="posts">' + more + "</ul>" if more else ""}"""
        url = f"{site}/blog/{p['slug']}/"
        org = {"@type": "Organization", "name": "Find a Show", "url": site + "/"}
        ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p["description"],
              "datePublished": p["date"], "mainEntityOfPage": url, "image": f"{site}/assets/blog/{p['image']}.jpg", "author": org, "publisher": org}
        write(f"/blog/{p['slug']}/", page(f"{p['title']} | Find a Show", p["description"], f"/blog/{p['slug']}/", body, ld).replace(f'content="{site}/og.png"', f'content="{site}/assets/blog/{p["image"]}.jpg"'))
    body = f"""<p class="crumbs"><a href="/">Home</a></p>
<h1>Blog</h1>
<p class="lede">What's new, what's busy and what's touring, taken from the listings on Find a Show.</p>
<ul class="posts">{"".join(item(p) for p in posts)}</ul>
<p class="note">{IMPORTANT}</p>"""
    write("/blog/", page("Blog: new shows, tours and busy venues | Find a Show", "New shows, big tours and the busiest venues in the UK, from the listings on Find a Show.", "/blog/", body))
    home = root / "index.html"
    s = home.read_text(encoding="utf-8")
    if posts:
        cards = "".join(
            f'<li><a href="/blog/{p["slug"]}/"><img src="/assets/blog/{p["image"]}.jpg" alt="" width="900" height="506"{" loading=\"lazy\"" if n else ""}>'
            f'<span class="bc"><strong>{e(p["title"])}</strong><span class="bf"><span class="bl">Read the post</span><time datetime="{p["date"]}">{nice(p["d"])}</time></span></span></a></li>' for n, p in enumerate(posts[:8]))
        block = ('<section class="latest" aria-labelledby="latestTitle"><div class="lh"><h2 id="latestTitle">From the blog</h2><a href="/blog/">All posts</a>'
                 '<span class="ln"><button type="button" id="bPrev" aria-label="Previous posts"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button>'
                 '<button type="button" id="bNext" aria-label="Next posts"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg></button></span></div>'
                 f'<ul id="bTrack">{cards}</ul></section>')
        s2 = re.sub(r"<!--blog-->.*?<!--/blog-->", lambda m: f"<!--blog-->{block}<!--/blog-->", s, count=1, flags=re.S)
        if s2 != s:
            home.write_text(s2, encoding="utf-8")
    return [("/blog/", "weekly")] + [(f"/blog/{p['slug']}/", "monthly") for p in posts]
