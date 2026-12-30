# Jason Coleman Games

The website for my game kits, art, sound and tools: https://aaahoneydo-arch.github.io/jason-coleman-games/

Everything is sold on itch.io: https://jasonc101.itch.io

## Adding a product

    python3 tools/add_product.py /path/to/new.jsonl     # needs Python and Pillow

One JSON object per line. It makes the pictures and the product page, puts the card first in its group,
and updates the counts, products.json and sitemap.xml. Picture paths are relative to the .jsonl file.
It stops if the slug is already there.

    {"slug":"…", "name":"Card and page name", "title":"Name: what it is (formats)", "price":9.99, "sale":false,
     "url":"https://jasonc101.itch.io/…", "group":"3d", "line":"card sentence", "what":"sentence by the price",
     "words":"search words", "cover":"cover_1260x1000.png", "cover_alt":"…",
     "pictures":[{"file":"shot1.png","caption":"…"}], "intro":["…","…"], "inside":[["Heading","text"]],
     "good_for":["…"], "before":["…","Made with AI tools."], "formats":"…", "licence":"…",
     "related":["slug-of-a-product-on-the-front-page", "…", "…"]}

- `group`: free, audio, kits, code, pixel, art, 3d or writing.
- `"sale":false` shows a plain price. Leave it out if the product is in the store sale (50% struck-out price).
- Put no price in pictures. Check the price on the public itch.io page.
- Then look at the pages at desktop and phone width (`python3 -m http.server`) before pushing.
- Not done by the script: the All-Access Pass page's download count and size (also in the Pass text on the front page).
- End commit messages with `[skip ci]`.
