#!/usr/bin/env python3
"""Rebuild d-stores.js, the online deals the site shows next to the clearance list.

  big     deals at Walmart, Target and other large stores, from DealNews' public RSS feeds. Their terms allow public use
          when DealNews is named and the text and links are left alone, so titles, pictures and links are copied as they are.
  again   refurbished and open-box deals, from DealNews' feeds for those, under the same terms.
  kids    deals on toys, kids' clothes and baby things, from DealNews' feeds for those, under the same terms.
  online  deals from partner stores, from the public deal list on Penny Clearance. When a brand that approved us has almost nothing
          there, its own shop's public product list is read instead (`own_shop`).
  partners  the websites whose links the page turns into our partner links (tools/partners.py).

Each part is kept as it was if the new one looks wrong. The page hides a part that is too old, and every deal past its end date.

  python3 tools/stores.py [--only big|again|kids|online]
"""
import argparse, collections, concurrent.futures as cf, datetime as dt, email.utils, io, json, os, re, sys, time, urllib.parse, urllib.request, urllib.robotparser
import xml.etree.ElementTree as ET
from PIL import Image
from deals import CAPS, look
from partners import approved, for_page, known, paid

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'd-stores.js')
NEWS, PICS, SHOPIFY = 'https://www.dealnews.com/', 'https://d.dlnws.com/', 'https://cdn.shopify.com/s/files/1/'
# Amazon lets a site show only the prices its own program sends, so no feed's Amazon deals are kept.
NOT_OURS = re.compile(r'amazon\b', re.I)
BIG = [('Walmart', 's321/Walmart'), ('Target', 's318/Target'), ('Best Buy', 's560/Best-Buy'), ("Lowe's", 's1308/Lowes'),
       ('Home Depot', 's958/Home-Depot'), ('Costco', 's897/Costco'), ("Sam's Club", 's857/Sams-Club'), ("Kohl's", 's1009/Kohls'), ("Macy's", 's288/Macys'),
       ('Walgreens', 's289/Walgreens'), ('Staples', 's274/Staples'), ('eBay', 's50/eBay'), ('Woot', 's1692/Woot-An-Amazon-Company')]
PER_STORE, FRESH_DAYS, OLDEST_DAYS = 16, 10, 30  # a deal with no end date counts as over after 10 days
PENNY = 'https://thtliteakxkqkcejncpm.supabase.co/functions/v1/'
NOW = dt.datetime.now(dt.timezone.utc)


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def get(url, opener=urllib.request.build_opener()):
    return opener.open(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; feed reader)'}), timeout=25)


def when(text):
    t = email.utils.parsedate_to_datetime(text) if ',' in text else dt.datetime.fromisoformat(text)
    return t.astimezone(dt.timezone.utc)


def store(xml, named=False, oldest=OLDEST_DAYS, most=PER_STORE):
    """One feed as [title, link, picture, posted, ends], newest first, with the store in front when named."""
    ns, out, seen = {'d': 'dn', 'm': 'http://search.yahoo.com/mrss/'}, [], set()
    root = ET.fromstring(xml)
    ns['d'] = next((e.tag[1:].split('}')[0] for e in root.iter() if e.tag.endswith('}retailer')), 'none')
    for i in root.iter('item'):
        title, link, posted = ((i.findtext(k) or '').strip() for k in ('title', 'link', 'pubDate'))
        m = i.find('m:content', ns)
        pic, ends = m.get('url', '') if m is not None else '', (i.findtext('d:expires', '', ns) or '').strip()
        if not title or not posted or title.startswith('Upcoming') or not link.startswith(NEWS) or not pic.startswith(PICS) or link in seen:
            continue
        posted, ends = when(posted), when(ends) if ends else None
        if (ends and ends < NOW) or (NOW - posted).days >= (oldest if ends else FRESH_DAYS):
            continue
        seen.add(link)
        out.append([(i.findtext('d:retailer', '', ns) or '').strip()] * named + [title, link[len(NEWS):], pic[len(PICS):], f'{posted:%Y-%m-%dT%H:%MZ}', f'{ends:%Y-%m-%dT%H:%MZ}' if ends else ''])
    return sorted(out, key=lambda x: x[-2], reverse=True)[:most]


def big(old):
    out, was = [], dict(old or [])
    for n, (name, path) in enumerate(BIG):
        time.sleep(2 if n else 0)  # the pace their robots.txt asks for
        try:
            deals = store(get(f'{NEWS}{path}/?rss=1').read())
        except Exception as e:
            print('no feed today:', name, type(e).__name__, e, file=sys.stderr)
            deals = [x for x in was.get(name, []) if not x[4] or when(x[4].replace('Z', '+00:00')) > NOW]
        if len(deals) >= 3:
            out.append([name, deals])
    if len(out) < 5 or sum(len(d) for _, d in out) < 40:
        raise ValueError(f'only {len(out)} stores with deals')
    return out


AGAIN = ['f9/Refurbished', 'f1906/Open-Box', 'c142/Electronics/f9/Refurbished', 'c196/Home-Garden/f9/Refurbished', 's1692/Woot-An-Amazon-Company/f9/Refurbished', 's50/eBay/f9/Refurbished']
USED = [('o', r'open[- ]?box'), ('r', r'refurb|renewed|recertified|reconditioned|\brestored|factory[- ]blem|resold')]
KIND = [('TV, sound and games', r'headphone|earbud|airpods|jbuds'),
        ('Phones and watches', r'phone|galaxy (?:z|s\d|a\d)|pixel|smart ?watch|\bwatch|garmin|fitbit'),
        ('Computers', r'laptop|\bdell\b|macbook|\bmac\b|imac|desktop|latitude|optiplex|thinkpad|chromebook|monitor|tablet|ipad|\btab\b|\bssd\b|router|network|printer|\bups\b'),
        ('TV, sound and games', r'\btv|soundbar|speaker|bose|sonos|projector|playstation|\bps5|xbox|nintendo|switch|quest|camera|gopro|glasses|game')]


def again(old):
    out, seen = [], set()
    for n, path in enumerate(AGAIN):
        time.sleep(2 if n else 0)
        try:
            deals = store(get(f'{NEWS}{path}/?rss=1').read(), named=True, most=60)
        except Exception as e:
            print('no feed today:', path, type(e).__name__, e, file=sys.stderr)
            continue
        for d in deals:
            how = next((k for k, w in USED if re.search(w, d[1], re.I)), '')
            if not how or not d[0] or NOT_OURS.match(d[0]) or d[1] in seen or re.search(r'auction|bidding|ebay live', d[1], re.I):
                continue
            seen.add(d[1])
            out.append([*d, how, next((k for k, w in KIND if re.search(w, d[1], re.I)), 'Home and tools')])
    if len(out) < 6:
        raise ValueError(f'only {len(out)} refurbished deals')
    return sorted(out, key=lambda x: x[4], reverse=True)[:60]


FOR_KIDS = [('Toys and games', 'c226/Gaming-Toys/Toys-Hobbies'), ('Clothes and shoes', 'c205/Clothing-Accessories/Kids-Clothes'), ('Baby', 'c224/Home-Garden/Babies-Kids-Items')]
GROWN = re.compile(r"\badults?\b|toilet paper|paper towel|video game|for nintendo|\bps[45]\b|xbox|stress ball|\bdude wipes|\btopps|collectibles", re.I)


def kids(old):
    out, seen = [], set()
    for n, (kind, path) in enumerate(FOR_KIDS):
        time.sleep(2 if n else 0)
        try:
            deals = store(get(f'{NEWS}{path}/?rss=1').read(), named=True, most=25)
        except Exception as e:
            print('no feed today:', path, type(e).__name__, e, file=sys.stderr)
            continue
        for d in deals:
            if d[0] and not NOT_OURS.match(d[0]) and not NOT_OURS.search(d[1]) and d[1] not in seen and not GROWN.search(d[1]):
                seen.add(d[1])
                out.append([re.sub(r'^Woot.*', 'Woot', re.sub(r' Store$', '', d[0])), *d[1:], kind])
    if len(out) < 5:
        raise ValueError(f'only {len(out)} deals for kids')
    return sorted(out, key=lambda x: x[4], reverse=True)[:45]


def words(title, shop):
    """A partner store's long title, cut down to what the thing is."""
    n = re.sub(r'[™®©]|\s*\([^)]*\)?', '', title).replace('’', "'")
    n = re.sub(r'^%s\s+' % re.escape(shop), '', n, flags=re.I)
    n = re.sub(r'(?<!\S)[A-Z]{2,3}-[A-Z]{1,3}\d{2,}\w*(?!\S)', '', n).strip()  # a maker's product code, such as RP-PC1043
    n = re.split(r'\s+[-–]\s+|\s+with\s+|\s+w/\s*|\s+for\s+|,\s+', n, flags=re.I)[0].strip(' ,.-')
    w = [x.lower() if re.fullmatch(r"(?:\d+-)?[A-Z][a-z']+(?:-[A-Z]?[a-z]+)*", x) and x.lower() not in CAPS else x for x in n.split()] or ['']
    w = w[:-1] if w[-1] == 'toy' and len(w) > 3 else w
    w[0] = w[0][:1].upper() + w[0][1:]
    short = ' '.join(w[-2:])
    return ' '.join(w), short[:1].upper() + short[1:]


def own_shop(slug, name, site):
    """Marked-down products from a brand's own public product list (/products.json, which shops built on Shopify have), in the same
    shape as our deal list. Only for brands that approved us, only when their robots.txt allows it, only shops that sell in dollars."""
    base, out = f'https://{site}', []
    if paid(base + '/') == base + '/':
        return []
    try:
        robots = urllib.robotparser.RobotFileParser()
        robots.parse(get(base + '/robots.txt').read().decode('utf8', 'replace').splitlines())
        if not robots.can_fetch('feed reader', base + '/products.json') or json.load(get(base + '/meta.json')).get('currency') != 'USD':
            print('not read:', name, file=sys.stderr)
            return []
        items = json.load(get(base + '/products.json?limit=250'))['products']
    except Exception as e:
        print('no product list of its own:', name, type(e).__name__, str(e)[:60], file=sys.stderr)
        return []
    for p in items:
        # the price and the regular price must belong to the same size or color
        best = min(((round(float(v['price']) * 100), round(float(v.get('compare_at_price') or 0) * 100), v['id']) for v in p.get('variants', []) if v.get('available')),
                   key=lambda v: v[0] / (v[1] or v[0] or 1), default=None)
        pic = (p.get('images') or [{}])[0].get('src') or ''
        if best and 0 < best[0] < best[1] and pic:
            out.append({'id': f'{slug}-{p["id"]}', 'title': p['title'], 'retailer_name': name, 'retailer_slug': slug, 'price_cents': best[0], 'regular_price_cents': best[1],
                        'historical': False, 'availability': 'in_stock', 'url': paid(f'{base}/products/{p["handle"]}?variant={best[2]}'), 'pic': pic})
    print('its own product list:', name, len(items), 'products,', len(out), 'marked down', file=sys.stderr)
    return out


MOST = 36


def online():
    """Up to 36 partner deals at 20% off or more: one of each kind of thing, at most five from one store, and every store gets a place first."""
    rows, shops = {}, []
    ask = lambda q: json.load(get(f'{PENNY}deal-feed?{q}'))['items']
    for q in ('sort=discount', 'sort=fresh', 'min_discount=50'):
        for x in ask(q):
            rows[x['id']] = x
    # every brand that approved us is asked by name, so a new one shows up without anyone adding it
    shops = sorted({x['retailer_slug'] for x in rows.values()} | set(approved()))[:60]
    for s in shops:
        for x in ask('sort=discount&retailer=' + urllib.parse.quote(s)):
            rows[x['id']] = x
    have = collections.Counter(x['retailer_slug'] for x in rows.values() if x['price_cents'] and x['price_cents'] <= (x['regular_price_cents'] or 0) * .8)
    few = [(s, b[0], b[1]) for s, b in approved().items() if have[s] < 3 and b[1]]
    with cf.ThreadPoolExecutor(6) as p:
        for l in p.map(lambda b: own_shop(*b), few):
            rows.update((x['id'], x) for x in l)
    picked, kind, per = [], set(), collections.Counter()
    best = sorted(rows.values(), key=lambda x: (x['price_cents'] or 0) / (x['regular_price_cents'] or 1))
    for most, x in [(1, x) for x in best] + [(5, x) for x in best]:
        now, was = x['price_cents'] or 0, x['regular_price_cents'] or 0
        aff = urllib.parse.urlparse(x['url'])
        page = urllib.parse.urlparse(urllib.parse.parse_qs(aff.query).get('u', [''])[0])
        name, short = words(x['title'], x['retailer_name'])
        if x['historical'] or x['availability'] != 'in_stock' or not 500 <= now <= was * .8 or page.scheme != 'https' or re.match(r'/[a-z]{2}-(?!us)[a-z]{2}/', page.path) or not 2 <= len(name.split()) <= 9 or len(name) > 62 or re.search(r'&|decor', name):
            continue
        thing = short.lower().split()[-1].rstrip('s')
        if thing in kind or per[x['retailer_slug']] >= most:
            continue
        pic = x.get('pic')
        if not pic:
            try:
                get(f'{PENNY}public-offer-image?offer_id={x["id"]}&size=thumb', urllib.request.build_opener(Stay))
                continue
            except urllib.error.HTTPError as e:
                pic = e.headers.get('location') or ''
        if not pic.startswith(SHOPIFY) or '?' not in pic or re.search('amazon', pic, re.I):  # a picture made for Amazon stays off the site
            continue
        pic = re.sub(r'&(width|height)=\d+', '', pic)
        try:
            im = Image.open(io.BytesIO(get(pic + '&width=400').read()))
        except Exception as e:
            print('no photo:', name, type(e).__name__, file=sys.stderr)
            continue
        square = Image.new('RGB', [max(im.size)] * 2, 'white')
        square.paste(im.convert('RGB'))
        mode, box, clean = look(square)
        box = [0, 0, *im.size] if mode == 'p' else box
        kind.add(thing)
        per[x['retailer_slug']] += 1
        keep = '&'.join(p for p in page.query.split('&') if p.startswith('variant='))
        logo = re.fullmatch(r'/c/\d+/\d+/(\d+)', aff.path)
        picked.append([x['retailer_name'], name, now, was, x['url'] if PAID and logo else f'https://{page.netloc}{page.path}' + (f'?{keep}' if keep else ''), pic[len(SHOPIFY):],
                       int(logo[1]) if logo else 0, box, mode, *im.size, short if len(short) <= 22 else short.split()[-1].capitalize()])
        if len(picked) == MOST:
            break
    if len(picked) < 5:
        raise ValueError(f'only {len(picked)} partner deals')
    return sorted(picked, key=lambda x: x[2] / x[3])


# Turn on only after savingsfor.me is listed as a website in the owner's Impact account. Online deals then use that account's
# own links, and the site marks each one as an affiliate link by itself.
PAID = True


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--only', choices=['big', 'again', 'kids', 'online'])
    a = a.parse_args()
    data = {'bigMade': '', 'big': [], 'againMade': '', 'again': [], 'kidsMade': '', 'kids': [], 'onlineMade': '', 'online': [], 'partners': []}
    if os.path.exists(OUT):
        data.update(json.loads(re.search(r'const STORES=(\{.*\});', open(OUT).read(), re.S)[1]))
    failed = []
    for part, make in (('big', lambda: big(data['big'])), ('again', lambda: again(data['again'])), ('kids', lambda: kids(data['kids'])), ('online', online)):
        if a.only and part != a.only:
            continue
        try:
            data[part], data[part + 'Made'] = make(), f'{NOW:%Y-%m-%dT%H:%MZ}'
        except Exception as e:
            failed.append(part)
            print(f'kept the old {part} deals: {type(e).__name__} {e}', file=sys.stderr)
    if a.only in (None, 'online'):
        if known():  # an empty list means nobody is approved; only a failed read keeps the last one
            data['partners'] = for_page()
    J = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    rows = lambda l: '[\n' + ',\n'.join(map(J, l)) + '\n]'
    text = ('// Made by tools/stores.py. Do not edit by hand. "big", "again" and "kids" come from DealNews (dealnews.com), in their words and with their links.\nconst STORES={'
            + f'"bigMade":{J(data["bigMade"])},"againMade":{J(data["againMade"])},"kidsMade":{J(data["kidsMade"])},"onlineMade":{J(data["onlineMade"])},"partners":{J(data["partners"])},"online":{rows(data["online"])},\n"again":{rows(data["again"])},\n"kids":{rows(data["kids"])},\n"big":[\n'
            + ',\n'.join(f'[{J(n)},{rows(d)}]' for n, d in data['big']) + '\n]};\n')
    if 'supabase' in text or not PAID and re.search(r'/c/\d+/\d+/\d+\?', text):
        sys.exit('kept the old file: it held an internal address, or a partner link while those are off')
    open(OUT, 'w').write(text)
    print(len(data['online']), 'partner deals,', len(data['again']), 'refurbished and open-box,', len(data['kids']), 'for kids,', {n: len(d) for n, d in data['big']}, len(text) // 1024, 'KB')
    if failed:
        sys.exit('not refreshed: ' + ', '.join(failed))


if __name__ == '__main__':
    main()
