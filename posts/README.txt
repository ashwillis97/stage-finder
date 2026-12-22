How to write a post for findashow.co.uk
=======================================
One file per post: posts/<simple-web-address>.md. Copy the layout of an existing post. Then run:
    python scripts/build_pages.py
which makes the /blog/ pages, the sitemap and the "From the blog" block on the homepage.

Facts
- Run "python scripts/blog_facts.py" first. Every date, count, title and venue must come from it or from shows.json.
  Check each one again with "python scripts/blog_facts.py --find WORDS" before publishing.
- Look for title variants of the same show ("Romesh Ranganathan" and "Romesh Ranganathan Will Change Your Life") and
  for one night listed under two venues. Do not state a count or a last date that these would change.
- Counts are listings, not sales. Never write best-selling, most popular, selling fast, must-see or critically acclaimed.
- "Added this week" means added to Find a Show. Never write "just announced" unless the venue's or act's own page
  confirms the announcement date.
- UK venues only. Leave out anything that looks wrong or that you cannot confirm.
- Say only what is certain about a show or act. No invented plots, quotes, prices, reviews or opinions of shows seen.

Photo
- Add an "image:" line with a name from posts/images.json. Pick one whose use_for suits the subject, and avoid any used in
  the last three posts. Use only photos in that file. Never add a poster, a press photo or anything from a venue's site.

Usefulness
- One clear question per post that a theatre-goer would ask. Work something out from the listings that a venue's own
  site can't tell them. If there is nothing worth saying this time, publish nothing.
- Do not repeat a subject, or reuse a structure, from the last six posts.

Style
- Read posts/HUMANIZER.txt in full before you write, and keep its patterns out of the first draft. Before publishing, check
  the title, description, headings and every sentence against it again, and rewrite anything that matches.
- UK English, plain and friendly, 300 to 600 words. Short sentences, sentence-case headings.
- No emoji, no exclamation marks of your own, no "whether you're X or Y", no "from X to Y" lists, no rule-of-three
  padding, no closing summary, no em dashes.
- Link venues to their page on the site. Use a table only when there are dates or numbers to compare.
