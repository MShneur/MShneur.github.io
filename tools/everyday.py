#!/usr/bin/env python3
"""Rebuild the everyday prices behind "Is it cheaper?" on the site. Once a day is enough: neither source changes faster.

  d-shelf.json    shelf prices people read off tags and receipts in US stores, from Open Prices (prices.openfoodfacts.org).
                  Open data under the ODbL, so this file is too. Nothing from a store or from our own lists is mixed into it,
                  and the names of the people who sent prices in are left out.
  d-staples.json  current deals on things people buy every month, from DealNews' search feeds, in their words and with their links.

Each file is kept as it was if the new one looks wrong.

  python3 tools/everyday.py [--only shelf|staples] [--if-older HOURS] [--dumps FOLDER]
"""
import argparse, collections, datetime as dt, gzip, json, os, re, sys, tempfile, time, urllib.parse, shutil
from stores import NEWS, NOT_OURS, NOW, get, store

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
DUMPS = 'https://prices.openfoodfacts.org/data/'
DAYS = 180
STATES = dict(zip(('Alabama,Alaska,Arizona,Arkansas,California,Colorado,Connecticut,Delaware,District of Columbia,Florida,Georgia,Hawaii,Idaho,Illinois,Indiana,Iowa,Kansas,Kentucky,'
                   'Louisiana,Maine,Maryland,Massachusetts,Michigan,Minnesota,Mississippi,Missouri,Montana,Nebraska,Nevada,New Hampshire,New Jersey,New Mexico,New York,North Carolina,'
                   'North Dakota,Ohio,Oklahoma,Oregon,Pennsylvania,Rhode Island,South Carolina,South Dakota,Tennessee,Texas,Utah,Vermont,Virginia,Washington,West Virginia,Wisconsin,Wyoming').split(','),
                  'AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split()))
STAPLES = ['paper towels', 'toilet paper', 'facial tissues', 'laundry detergent', 'fabric softener', 'dryer sheets', 'dish soap', 'dishwasher detergent', 'trash bags', 'storage bags',
           'aluminum foil', 'paper plates', 'sponges', 'disinfecting wipes', 'cleaner', 'hand soap', 'body wash', 'shampoo', 'deodorant', 'toothpaste', 'razors', 'diapers', 'baby wipes',
           'batteries', 'light bulbs', 'air filters', 'coffee', 'k-cups', 'tea', 'cereal', 'snacks', 'protein bars', 'candy', 'sparkling water', 'soda', 'olive oil', 'peanut butter', 'pasta',
           'dog food', 'cat food', 'cat litter', 'vitamins', 'sunscreen']


def ounces(x):
    q, u = x.get('product_quantity'), (x.get('product_quantity_unit') or '').lower()
    k = {'g': 28.3495, 'ml': 29.5735}.get(u)
    return round(float(q) / k, 1) if q and k and 0 < float(q) < 50000 else 0


def shelf(folder):
    rows = lambda f: (json.loads(l) for l in gzip.open(os.path.join(folder, f + '.jsonl.gz'), 'rt', encoding='utf-8'))
    for f in ('locations', 'prices', 'products'):
        path = os.path.join(folder, f + '.jsonl.gz')
        if not os.path.exists(path):
            with get(f'{DUMPS}{f}.jsonl.gz') as r, open(path, 'wb') as w:
                shutil.copyfileobj(r, w)
    where = {}
    for l in rows('locations'):
        m = re.search(r', ([A-Z][A-Za-z ]+), \d{5}(?:-\d+)?, United States$', l.get('osm_display_name') or '')
        if l.get('osm_address_country_code') == 'US' and m and m[1] in STATES:
            where[l['id']] = (l.get('osm_brand') or l['osm_name'], l.get('osm_address_city') or '', STATES[m[1]])
    first, last, best = f'{NOW - dt.timedelta(DAYS):%Y-%m-%d}', f'{NOW + dt.timedelta(1):%Y-%m-%d}', {}
    for p in rows('prices'):
        cents = round(float(p['price'] or 0) * 100)
        if p['type'] != 'PRODUCT' or p['currency'] != 'USD' or p['location_id'] not in where or p.get('duplicate_of') or not first <= (p['date'] or '') <= last or not 10 <= cents <= 30000:
            continue
        k = (p['product_id'], where[p['location_id']])
        if k not in best or p['date'] > best[k][1]:  # the newest price at each store
            best[k] = (cents, p['date'], int(bool(p['price_is_discounted'])))
    at = collections.defaultdict(list)
    for (pid, place), v in best.items():
        at[pid].append((place, v))
    goods = [x for x in rows('products') if x['id'] in at and (x.get('product_name') or '').strip()]
    tag = lambda x: {t[3:] for t in x.get('categories_tags') or [] if re.fullmatch(r'en:[a-z][a-z0-9-]+', t)}
    uses = collections.Counter(t for x in goods for t in tag(x))
    tags = sorted(t for t, n in uses.items() if 4 <= n <= 700 and t != 'undefined')
    places = sorted({p for x in goods for p, _ in at[x['id']]})
    T, S, out = {t: i for i, t in enumerate(tags)}, {p: i for i, p in enumerate(places)}, []
    for x in goods:
        name = re.sub(r'\s+', ' ', x['product_name']).strip()[:90]
        name = name.title() if name.isupper() else name[0].upper() + name[1:]
        code = x['code'].zfill(13)
        m = re.fullmatch(r'https://images\.openfoodfacts\.org/images/products/%s/front_(\w+\.\d+)\.400\.jpg' % re.escape('/'.join((code[:3], code[3:6], code[6:9], code[9:]))), x.get('image_url') or '')
        out.append([code, name, (x.get('brands') or '').split(',')[0].strip()[:40], ounces(x), m[1] if m else '', sorted(T[t] for t in tag(x) if t in T),
                    sorted(([S[p], c, d, s] for p, (c, d, s) in at[x['id']]), key=lambda r: (r[1], r[0]))])
    if len(out) < 5000 or len({p[0] for p in places}) < 20:
        raise ValueError(f'only {len(out)} products')
    return {'about': 'Shelf prices from Open Prices (https://prices.openfoodfacts.org) and products from Open Food Facts, (c) their contributors. This file is open data under the ODbL 1.0: https://opendatacommons.org/licenses/odbl/1-0/',
            'made': f'{NOW:%Y-%m-%dT%H:%MZ}', 'places': places, 'tags': tags, 'items': sorted(out)}


def staples():
    seen, stem = {}, lambda w: re.sub(r'(?<=[a-z]{2})(es|s)$', '', w)
    for n, q in enumerate(STAPLES):
        time.sleep(2 if n else 0)  # the pace their robots.txt asks for
        try:
            xml = get(f'{NEWS}?rss=1&search={urllib.parse.quote_plus(q)}').read()
        except Exception as e:
            print('no feed today:', q, type(e).__name__, e, file=sys.stderr)
            continue
        need = {stem(w) for w in re.findall(r'[a-z]+', q) if len(w) > 1}
        for shop, *d in store(xml, named=True, oldest=75, most=80):
            if not NOT_OURS.match(shop) and need <= {stem(w) for w in re.findall(r'[a-z]+', d[0].lower())}:
                seen[d[1]] = [shop, *d]
    if len(seen) < 25:
        raise ValueError(f'only {len(seen)} deals')
    return {'about': 'Deals found by DealNews (https://www.dealnews.com). The titles, pictures and links are theirs.', 'made': f'{NOW:%Y-%m-%dT%H:%MZ}', 'items': sorted(seen.values(), key=lambda d: d[3], reverse=True)}


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--only', choices=['shelf', 'staples'])
    a.add_argument('--if-older', type=float, default=0, metavar='HOURS')
    a.add_argument('--dumps', default='')
    a = a.parse_args()
    failed = []
    with tempfile.TemporaryDirectory() as tmp:
        for part, make in (('shelf', lambda: shelf(a.dumps or tmp)), ('staples', staples)):
            path = os.path.join(HERE, f'd-{part}.json')
            if a.only and part != a.only:
                continue
            if a.if_older and os.path.exists(path) and NOW - dt.datetime.fromisoformat(json.load(open(path))['made'].replace('Z', '+00:00')) < dt.timedelta(hours=a.if_older):
                print(part, 'is recent enough')
                continue
            try:
                d = make()
            except Exception as e:
                failed.append(part)
                print(f'kept the old {part} list: {type(e).__name__} {e}', file=sys.stderr)
                continue
            J = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
            items = d.pop('items')  # one item to a line, so a day's changes stay small
            text = J(d)[:-1] + ',"items":[\n' + ',\n'.join(map(J, items)) + '\n]}\n'
            open(path, 'w').write(text)
            print(part, len(items), 'items,', len(text) // 1024, 'KB,', len(gzip.compress(text.encode())) // 1024, 'KB sent')
    if failed:
        sys.exit('not refreshed: ' + ', '.join(failed))


if __name__ == '__main__':
    main()
