#!/usr/bin/env python3
"""Rebuild d-kids.json: everything for babies and kids that is on this site today, in one list other sites of ours can read.

Runs after the other lists and only picks from them, so a new store or partner brand shows up here by itself.
  https://savingsfor.me/d-kids.json   any website may load it (GitHub Pages allows that)

Each item: id, from, title, shop, price and was (cents, or null), kind, picture, link, paid, ends, here (its page on SavingsFor.me).
  from "online"     a product from a partner brand. Its link pays us, so "paid" is true: show "affiliate link" beside it.
  from "clearance"  a clearance product at The Home Depot. "price" is the lowest price seen at any store: say "as low as".
  from "dealnews"   found by DealNews. Show the credit, and leave the title, picture and link as they are.

  python3 tools/kids.py [clearance.json]
"""
import datetime as dt, json, os, re, sys, urllib.request
import words

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
KIDS = {'Baby', 'Toys and games'}
WORD = re.compile(r"\b(kids?|kid's|toddlers?|bab(?:y|ies)|infants?|child(?:ren)?(?:'s)?|boys'?|girls'?|lego|toys?|dolls?|barbie|pok[eé]mon|minecraft|paw patrol|bluey|hot wheels|nerf|xshot|stuffed animals?"
                  r"|play ?sets?|playhouse|play kitchen|swing sets?|sandbox|crayola|strollers?|cribs?|car seats?|diapers?|squishmallows?|ride-on|trampolines?|tricycles?)\b", re.I)
# made to keep children out of something, or named after a toy
NOT = re.compile(r"child[- ]?(?:proof|resistant|safety)|baby (?:blue|powder|oil)|toy hauler|topiary|stress ball|dog|cat\b|pet\b|puppy|boys? club|\bworlds for\b|playstation|xbox|nintendo", re.I)
SHOP = 'https://cdn.shopify.com/s/files/1/%s&width=600'
CLEAR = 24


def short(text, h=7):
    """The page's short code for a text (idOf and full in index.html)"""
    for c in text:
        h = (h * 31 + ord(c)) & 0xffffffff
    s = ''
    while h:
        h, d = divmod(h, 36)
        s = '0123456789abcdefghijklmnopqrstuvwxyz'[d] + s
    return s or '0'


def main():
    _, names, skip, at, _ = words.load(os.path.join(ROOT, 'text/about.txt'))
    kind = lambda t: words.place(t, names, skip, at)
    group = lambda t: kind(t)[0] if kind(t)[0] != 'More' else 'Toys and games'
    kid = lambda t: not NOT.search(t) and (WORD.search(t) or kind(t)[0] in KIDS)
    stores = json.loads(re.search(r'const STORES=(\{.*\});', open(os.path.join(ROOT, 'd-stores.js')).read(), re.S)[1])
    now, out = dt.datetime.now(dt.timezone.utc), []
    fresh = lambda k, days: stores.get(k) and now - dt.datetime.fromisoformat(stores[k].replace('Z', '+00:00')) < dt.timedelta(days=days)
    row = lambda **k: out.append({'price': None, 'was': None, 'ends': '', 'paid': False, 'here': '', **k})
    if fresh('onlineMade', 3):
        for shop, name, price, was, url, pic, *_ in stores['online']:
            if kid(name) or shop == 'Tiny Land':  # a toy company
                i = 'on-' + short(url)
                row(id=i, **{'from': 'online'}, title=name, shop=shop, price=price, was=was, kind=group(name), picture=SHOP % pic, link=url, paid='/c/' in url, here='https://savingsfor.me/#/deal/' + i)
    try:
        src = open(sys.argv[1]).read() if len(sys.argv) > 1 else urllib.request.urlopen(urllib.request.Request(words.LIST, headers={'User-Agent': 'Mozilla/5.0 (compatible; feed reader)'}), timeout=60).read()
        j = json.loads(src)
        col = {f: i for i, f in enumerate(j['fields'])}
        l = [{f: v[i] for f, i in col.items()} for v in j['items']]
        l = [r for r in l if 1 < int(r['lowest_c']) <= int(r['common_c']) < int(r['usual_c']) and len(r['photo'] or '') == 32 and kid(r['name'])]
        picks = {x[9]: x[0] for x in map(json.loads, re.findall(r'^(\["[a-z0-9-]+",".*\]),?$', open(os.path.join(ROOT, 'd-deals.js')).read(), re.M)) if len(x) > 9}
        for r in sorted(l, key=lambda r: -int(r['stores']))[:CLEAR]:
            pic = re.sub(r'(.{8})(.{4})(.{4})(.{4})', r'\1-\2-\3-\4-', r['photo'])
            i = picks.get(pic) or 'hd-' + pic[:8] + short(re.sub('[™®©]', '', r['name']).strip())
            page = 'https://savingsfor.me/#/item/' + i
            row(id=i, **{'from': 'clearance'}, title=r['name'], shop='The Home Depot', price=int(r['lowest_c']), was=int(r['usual_c']), kind=group(r['name']),
                picture=f'https://images.thdstatic.com/productImages/{pic}/svn/item-64_600.jpg', link=page, here=page)
    except Exception as e:
        print('no clearance list today:', type(e).__name__, e, file=sys.stderr)
    if fresh('bigMade', 2):
        ours, seen = [(s, d, '') for s, l in stores['big'] for d in l], set()
        if fresh('kidsMade', 2):
            ours = [(d[0], d[1:6], d[6]) for d in stores['kids']] + ours
        for shop, deal, sure in ours:  # sure: its kind, when it came from a feed that is only for kids
                title, link, pic, _, ends = deal
                if title not in seen and (sure or kid(title)) and not (ends and dt.datetime.fromisoformat(ends.replace('Z', '+00:00')) < now):
                    seen.add(title)
                    row(id='dn-' + re.sub(r'\D', '', link.split('/')[-1])[:12], **{'from': 'dealnews'}, title=title, shop=shop, kind=sure or group(title),
                        picture='https://d.dlnws.com/' + pic, link='https://www.dealnews.com/' + link, ends=ends)
    if not out:
        sys.exit('kept the old list: nothing for kids was found')
    head = {'made': f'{now:%Y-%m-%dT%H:%MZ}', 'credit': 'Some deals found by DealNews, https://www.dealnews.com/', 'paid_note': 'Links with paid true are affiliate links. Say so beside each one.'}
    open(os.path.join(ROOT, 'd-kids.json'), 'w').write(json.dumps(head, ensure_ascii=False)[:-1] + ',"items":[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in out) + '\n]}\n')
    print(len(out), 'things for kids:', {f: sum(x['from'] == f for x in out) for f in ('online', 'clearance', 'dealnews')})


if __name__ == '__main__':
    main()
