#!/usr/bin/env python3
"""Add new products to the site: python3 tools/add_product.py [--pass P,D,G] [path/to/new.jsonl]
One JSON object per line; picture paths are relative to the .jsonl file.
--pass is what the All-Access Pass page on itch.io says today: products, downloads, size in GB.
Without it the script asks. See README.md."""
import datetime, html, json, pathlib, re, sys
from PIL import Image, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = 'https://aaahoneydo-arch.github.io/jason-coleman-games/'
TEMPLATE = 'graveyard-and-crypt-3d-props'
SIZES = 'sizes="(max-width:40rem) 116px, (max-width:64rem) 30vw, (max-width:84rem) 24vw, 300px" width="630" height="500" loading="lazy" decoding="async"'
esc = lambda s: html.escape(str(s), quote=True)
read = lambda p: (ROOT / p).read_text(encoding='utf-8')
def write(p, s):
    (ROOT / p).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / p).write_text(s, encoding='utf-8')
def compact(d):
    return json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

def frame(im, size):
    """Fit the whole picture into size; fill what is left with its corner colour."""
    im = im.convert('RGB')
    return ImageOps.pad(im, size, Image.LANCZOS, color=im.getpixel((2, im.height - 3)))

def save(im, rel, q=84):
    (ROOT / rel).parent.mkdir(parents=True, exist_ok=True)
    im.save(ROOT / rel, quality=q, **({'method': 6} if rel.endswith('webp') else {}))

def pictures(p, base):
    slug = p['slug']
    cover = frame(Image.open(base / p['cover']), (630, 500))
    save(cover, f'assets/covers/{slug}.webp')
    save(cover.resize((315, 250), Image.LANCZOS), f'assets/covers/{slug}-s.webp')
    for i, shot in enumerate(p['pictures'], 1):
        big = frame(Image.open(base / shot['file']), (1600, 900))
        save(big, f'assets/p/{slug}/{i:02}.webp')
        save(big.resize((960, 540), Image.LANCZOS), f'assets/p/{slug}/{i:02}-m.webp')
        save(big.resize((208, 117), Image.LANCZOS), f'assets/p/{slug}/{i:02}-s.webp')
        if i == 1:
            save(ImageOps.fit(big, (1200, 630), Image.LANCZOS), f'assets/p/{slug}/share.jpg', 86)

def price_html(p, data):
    """Price markup. A product with "sale": false gets a fixed price the sale script never touches."""
    c = round(p['price'] * 100)
    if not c:
        return '<span class="price"><b class="free">Free</b></span>'
    if p.get('sale') is False:
        return f'<span class="price"><b>${c/100:.2f}</b></span>'
    now = c * (100 - data['sale']['percent']) // 100
    return (f'<span class="price" data-price="{p["id"]}"><s><span class="vh">Normal price </span>${c/100:.2f}</s> '
            f'<b><span class="vh">Sale price </span>${now/100:.2f}</b></span>')

def ld_offer(p, url, data):
    o = {'@type': 'Offer', 'url': url, 'priceCurrency': 'USD', 'price': f"{p['price']:.2f}",
         'availability': 'https://schema.org/InStock'}
    if p.get('sale') is not False and p['price']:
        o['price'] = f"{round(p['price']*100)*(100-data['sale']['percent'])//100/100:.2f}"
        o['priceValidUntil'] = data['sale']['ends'][:10]
    return o

def front_card(p, data):
    s, n = p['slug'], esc(p['name'])
    return (f'\n<li class="card" data-gone="{s}" data-words="{esc(p["words"])}">\n'
            f'<img src="assets/covers/{s}-s.webp" srcset="assets/covers/{s}-s.webp 315w, assets/covers/{s}.webp 630w" {SIZES} alt="{esc(p["cover_alt"])}">\n'
            f'<div><h4><a href="products/{s}/">{n}</a></h4>\n<p class="line">{esc(p["line"])}</p>\n'
            f'<p class="row">{price_html(dict(p, id=s), data)} <a class="store" href="{p["url"]}" data-link="{s}" aria-label="{n} on itch.io">On itch.io</a></p></div></li>\n')

def related_card(front, slug):
    """Turn a front page card into a "Goes well with it" card for a product page."""
    m = re.search(rf'<li class="card" data-gone="[^"]*"[^>]*>(?:(?!</li>).)*?href="(?:products|books)/{re.escape(slug)}/".*?</li>', front, re.S)
    if not m:
        sys.exit(f'related product not on the front page: {slug}')
    c = m.group(0).replace('assets/covers/', '../../assets/covers/')
    c = re.sub(r'href="(products|books)/', r'href="../../\1/', c)
    return c.replace('<h4>', '<h3>').replace('</h4>', '</h3>')

def product_page(p, data, front, group_name):
    t = read(f'products/{TEMPLATE}/index.html')
    s, name, title, desc = p['slug'], esc(p['name']), esc(p['title']), esc(p['what'])
    url, group = f'{SITE}products/{s}/', p['group']
    pics = p['pictures']
    shot = lambda i, sfx='': f'../../assets/p/{s}/{i:02}{sfx}.webp'
    head = t[:t.index('<script type="application/ld+json"')]
    old_title = re.search(r'<meta property="og:title" content="([^"]*)"', head).group(1)
    old_desc = re.search(r'<meta name="description" content="([^"]*)"', head).group(1)
    old_alt = re.search(r'<meta property="og:image:alt" content="([^"]*)"', head).group(1)
    head = (head.replace(old_title, title).replace(old_desc, desc).replace(old_alt, esc(pics[0]['caption']))
            .replace(TEMPLATE, s))
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Product', 'name': p['name'], 'sku': s, 'description': p['what'],
         'image': [f'{SITE}assets/p/{s}/{i:02}.webp' for i in range(1, len(pics) + 1)], 'url': url,
         'brand': {'@type': 'Brand', 'name': 'Jason Coleman Games'}, 'offers': ld_offer(p, p['url'], data)},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE},
            {'@type': 'ListItem', 'position': 2, 'name': group_name, 'item': f'{SITE}#{group}'},
            {'@type': 'ListItem', 'position': 3, 'name': p['name'], 'item': url}]}]}
    style = t[t.index('<style>'):t.index('<p class="sale"')]
    top = t[t.index('<p class="sale"'):t.index('<main>')]
    slides = ''.join(
        f'<li data-cap="{esc(x["caption"])}"><a href="{shot(i)}"><img src="{shot(i,"-m")}" srcset="{shot(i,"-m")} 960w, {shot(i)} 1600w" sizes="(max-width:64rem) 100vw, 64vw" width="1600" height="900" alt="{esc(x["caption"])}" {"fetchpriority=high" if i == 1 else "loading=lazy"} decoding="async"></a></li>\n'
        for i, x in enumerate(pics, 1))
    thumbs = ''.join(
        f'<a href="{shot(i)}"><img src="{shot(i,"-s")}" width="208" height="117" loading="lazy" alt="Picture {i}: {esc(x["caption"])}"></a>\n'
        for i, x in enumerate(pics, 1))
    price = price_html(dict(p, id=s), data)
    until = '' if p.get('sale') is False or not p['price'] else f'<p class="until" data-sale>Winter sale, 50% off until {data["sale"]["ends_text"]}.</p>\n'
    button = esc(p.get('button', 'Buy on itch.io'))
    buy = f'<a class="btn main" href="{p["url"]}" data-link="{s}">{button}</a>'
    pay = esc(p.get('pay', 'You pay and download on itch.io.'))
    in_pass = p.get('pass', True)
    pass_line = '<p class="small">Also in the <a href="../all-access-pass/">All-Access Pass</a>, with all other packs.</p>\n' if in_pass else ''
    pass_link = '<a href="../all-access-pass/">Or get every pack with the All-Access Pass</a>' if in_pass else ''
    ul = lambda xs: '<ul>' + ''.join(f'<li>{esc(x)}</li>' for x in xs) + '</ul>'
    # the page's own price and those of the related cards, for the sale script before products.json arrives
    ids = [s] + re.findall(r'data-price="([^"]+)"', ''.join(related_card(front, r) for r in p['related']))
    prices = {r: next((x['price'] for x in data['products'] if x['id'] == r), None) for r in ids}
    cfg = compact({'sale': data['sale'], 'price': prices})
    tail = t[t.index('<footer>'):]
    tail = re.sub(r'(<script type="application/json" id="cfg">).*?(</script>)', lambda m: m.group(1) + cfg + m.group(2), tail, flags=re.S)
    body = f'''<main>
<nav class="crumbs" aria-label="You are here"><ol><li><a href="../../">Home</a></li><li><a href="../../#{group}">{esc(group_name)}</a></li><li aria-current="page">{name}</li></ol></nav>
<article>
<div class="show">
<h1>{name}</h1>
<section class="gallery" aria-label="Pictures">
<div class="stage"><ul class="track">
{slides}</ul></div>
<p class="under"><b class="cap" aria-live="polite">{esc(pics[0]["caption"])}</b> <span class="num">1 of {len(pics)}</span></p>
<div class="thumbs">
{thumbs}</div>
</section>
<div class="buy">
<p class="what">{desc}</p>
<p class="price">{price}</p>
{until}{buy}
<p class="small">{pay}</p>
{pass_line}<dl><dt>Formats</dt><dd>{esc(p["formats"])}</dd></dl>
</div>
</div>

<div class="text" id="text">
<div>
<div class="intro">{"".join(f"<p>{esc(x)}</p>" for x in p["intro"])}</div>
<section class="inside"><h2>What is inside</h2>
<dl>
{"".join(f"<div><dt>{esc(a)}</dt><dd>{esc(b)}</dd></div>" + chr(10) for a, b in p["inside"])}</dl></section>
</div>
<div class="side">
<section><h2>Good for</h2>{ul(p["good_for"])}</section>
<section><h2>Before you buy</h2>{ul(p["before"])}</section>
<section><h2>What you may do with it</h2><p>{esc(p["licence"])}</p></section>
</div>
</div>
<section class="end dark" aria-label="Buy {name}">
<div><h2>{name}</h2><p class="price">{price}</p></div>
<div class="acts">{buy}{pass_link}</div>
</section>
</article>
<section class="more"><h2>Goes well with it</h2>
<ul class="cards">
{chr(10).join(related_card(front, r) for r in p["related"])}</ul></section>
</main>
'''
    write(f'products/{s}/index.html',
          head + f'<script type="application/ld+json" id="ld">{compact(ld)}</script>\n' + style + top + body + tail)

def recount(front):
    total, per = 0, {}
    for m in re.finditer(r'<section class="group" id="([^"]+)".*?</section>', front, re.S):
        per[m.group(1)] = m.group(0).count('<li class="card"')
        total += per[m.group(1)]
    front = re.sub(r'(data-g="([a-z0-9]+)">[^<]*<span>)\d+', lambda m: m.group(1) + str(per[m.group(2)]), front)
    front = re.sub(r'(data-g="">All <span>)\d+', lambda m: m.group(1) + str(total), front)
    return re.sub(r'Search all \d+ pages', f'Search all {total} pages', front), total, per

def set_cfg(page, slug, price):
    m = re.search(r'(<script type="application/json" id="cfg">)(.*?)(</script>)', page, re.S)
    cfg = json.loads(m.group(2))
    cfg['price'][slug] = price
    return page[:m.start(2)] + compact(cfg) + page[m.end(2):]

def pass_numbers(given):
    """The three numbers of the All-Access Pass: one entry in products.json, written into the pages from there."""
    data = json.loads(read('products.json'))
    old = data['pass']
    keys = (('products', 'products'), ('downloads', 'downloads'), ('size_gb', 'size in GB'))
    if given:
        new = [int(x) for x in given.split(',')]
        if len(new) != 3:
            sys.exit('--pass wants three numbers: products,downloads,GB')
    elif sys.stdin.isatty():
        print(f'All-Access Pass numbers, as {old["url"]} says today (Enter keeps the old one).')
        new = [int(input(f'  {label} [{old.get(k, "")}]: ').strip() or old.get(k)) for k, label in keys]
    else:
        sys.exit('give the Pass numbers: --pass products,downloads,GB (see the Pass page on itch.io)')
    n, d, g = new
    edits = {
        'index.html': [(r'It is a big library[:,] (?:[\d,]+ products, )?about \d+ GB in \d+ downloads\.',
                        f'It is a big library: {n} products, about {g} GB in {d} downloads.')],
        'products/all-access-pass/index.html': [
            (r'\d+ downloads, \d+ GB\.', f'{d} downloads, {g} GB.'),
            (r'(?:[\d,]+ products in )?\d+ downloads, about \d+ GB together', f'{n} products in {d} downloads, about {g} GB together')]}
    done = {}
    for path, pairs in edits.items():
        page = read(path)
        for pattern, text in pairs:
            page, count = re.subn(pattern, text, page)
            if not count:
                sys.exit(f'{path}: the Pass sentence was not found, nothing written ({pattern})')
        done[path] = page
    for path, page in done.items():
        write(path, page)
    old.update(products=n, downloads=d, size_gb=g)
    write('products.json', json.dumps(data, ensure_ascii=False, indent=1))
    print(f'Pass: {n} products, {d} downloads, {g} GB')

def add(p, base):
    data = json.loads(read('products.json'))
    s = p['slug']
    if any(x['id'] == s for x in data['products']) or (ROOT / 'products' / s).exists():
        sys.exit(f'{s} is already on the site')
    front = read('index.html')
    group_name = re.search(rf'id="h-{p["group"]}">([^<]+)</h3>', front).group(1)
    pictures(p, base)

    entry = {'id': s, 'name': p['name'], 'price': p['price'], 'url': p['url']}
    if p.get('sale') is False:
        entry['sale'] = False
    data['products'].append(entry)
    write('products.json', json.dumps(data, ensure_ascii=False, indent=1))

    at = front.index('<ul class="cards">', front.index(f'<section class="group" id="{p["group"]}"')) + len('<ul class="cards">')
    front = front[:at] + '\n' + front_card(p, data).rstrip('\n') + front[at:]
    m = re.search(r'(<script type="application/ld\+json" id="ld">)(.*?)(</script>)', front, re.S)
    ld = json.loads(m.group(2))
    lst = next(x for x in ld['@graph'] if x.get('@type') == 'ItemList')
    lst['itemListElement'].append({'@type': 'ListItem', 'position': len(lst['itemListElement']) + 1, 'item': {
        '@type': 'Product', 'name': p['name'], 'sku': s, 'description': p['line'],
        'image': f'{SITE}assets/covers/{s}.webp', 'url': f'{SITE}products/{s}/',
        'brand': {'@type': 'Brand', 'name': 'Jason Coleman Games'}, 'offers': ld_offer(p, p['url'], data)}})
    lst['numberOfItems'] = len(lst['itemListElement'])
    front = front[:m.start(2)] + compact(ld) + front[m.end(2):]
    if p.get('sale') is not False and p['price']:
        front = set_cfg(front, s, p['price'])
    front, total, per = recount(front)
    write('index.html', front)

    product_page(p, data, front, group_name)

    today = datetime.date.today().isoformat()
    imgs = ''.join(f'<image:image><image:loc>{SITE}assets/p/{s}/{i:02}.webp</image:loc></image:image>'
                   for i in range(1, len(p['pictures']) + 1))
    sm = read('sitemap.xml').replace(
        '</urlset>', f'  <url><loc>{SITE}products/{s}/</loc><lastmod>{today}</lastmod>{imgs}</url>\n</urlset>')
    sm = re.sub(rf'(<loc>{re.escape(SITE)}</loc><lastmod>)[\d-]+', rf'\g<1>{today}', sm)
    write('sitemap.xml', sm)
    print(f'added {s}: {total} cards on the front page, {per}')

if __name__ == '__main__':
    args = sys.argv[1:]
    given = None
    if '--pass' in args:
        i = args.index('--pass')
        given, args = args[i + 1], args[:i] + args[i + 2:]
    pass_numbers(given)
    if args:
        src = pathlib.Path(args[0]).resolve()
        for line in src.read_text(encoding='utf-8').splitlines():
            if line.strip():
                add(json.loads(line), src.parent)
