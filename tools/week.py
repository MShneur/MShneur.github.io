#!/usr/bin/env python3
"""Rebuild d-week.json, this week's top ten, and the pictures and page people share.

Runs last, after every other list. It takes the best line from each list the site already has, one kind of saving at a
time. For company offers, best is what tools/rate.py says. Anything picked in the last four weeks waits its turn. The ten stay the same from Monday to Sunday. A pick that ends or drops out of its own list is replaced the same day,
and prices follow their list. Deals found by other sites are never picked. Member finds are never picked.

  week/index.html      the address to share. It has the picture and text for a link preview, then opens the real page.
  week/<monday>.jpg    the picture in the link preview
  week/<monday>-post.jpg  all ten in one picture, for a post

  python3 tools/week.py [--draw]    --draw makes the pictures again even if the ten did not change
"""
import datetime as dt, glob, html, io, json, os, re, sys, urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
at = lambda *p: os.path.join(ROOT, *p)
NOW = dt.datetime.now(dt.timezone.utc)
HERE = (NOW - dt.timedelta(hours=5)).date()  # the day in New York, near enough
MONDAY = HERE - dt.timedelta(days=HERE.weekday())
YELLOW, BLACK, MUTE = (255, 214, 10), (28, 33, 38), (95, 106, 116)
SOFT, FLOOR, LINE = (244, 245, 247), (227, 231, 234), (227, 230, 234)
HD, SHOP = 'https://images.thdstatic.com/productImages/%s/svn/item-64_600.jpg', 'https://cdn.shopify.com/s/files/1/%s&width=600'
DAY = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']


def money(c):
    return f'${c / 100:,.2f}'.replace('.00', '')


def load(name, pattern=None):
    try:
        s = open(at(name)).read()
        return json.loads(re.search(pattern, s, re.S)[1] if pattern else s)
    except Exception as e:
        print('without', name, type(e).__name__, e, file=sys.stderr)
        return {}


def drawn(s):
    """The brand font holds plain letters only, so anything else is swapped or left out of the pictures."""
    for a, b in {'‘': '’', '“': '"', '”': '"', '–': '-', '—': '-', 'é': 'e', '½': ' 1/2', '¼': ' 1/4', '¾': ' 3/4', '×': 'x'}.items():
        s = s.replace(a, b)
    return re.sub(r'\s+', ' ', re.sub(r'[^ -~¢·’‹›]', '', s))


def low(s):
    return s[0].lower() + s[1:] if re.match(r"[A-Z][a-z' ]", s) else s


def sources():
    """Every slot's candidates, best first: {slot: [item]}. An item is a dict the page and the pictures can both draw."""
    out, dis = {}, load('d-discounts.json')
    ok = lambda x: not x[-1] and (HERE - dt.date.fromisoformat(x[-2])).days < 90
    score = {x[0]: x[3] for x in load('d-top.json').get('items', [])}
    best = lambda l: sorted(l, key=lambda x: -score.get(x[0], 0))
    s = open(at('d-deals.js')).read()
    deals = json.loads(s[s.index('[', s.index('items:')):s.rindex(']') + 1])
    # id, name, dept, low, now, was, stores, since, iso, pic, box, mode, clean, label
    good = [x for x in deals if x[11] == 's' and x[12] and x[6] >= 40 and x[5] - x[3] >= 2500 and x[3] <= x[5] * .5]
    hd = lambda x: dict(id=x[0], t=x[1], f=money(x[3]), was=money(x[5]), s='as low as', n='Home Depot clearance. Stores can differ.', u=f'#/item/{x[0]}', pic=[x[9], x[10], x[11], 600, 600], say=f'{x[1]}, as low as {money(x[3])} at Home Depot. Regular {money(x[5])}. Stores can differ.')
    out['clearance'] = [hd(x) | {'dept': x[2]} for x in sorted(good, key=lambda x: x[3] / x[5])]
    out['clearance2'] = [hd(x) | {'dept': x[2]} for x in sorted(good, key=lambda x: x[3] - x[5])]
    out['drop'] = [dict(id=x[0], t=x[1], f=money(x[4]), was=money(x[2]), s=f'at {x[5]} stores', n=f'Home Depot stores cut it from {money(x[3])} this week.', u=f'#/item/{x[0]}', pic=[x[8], x[9], x[10], 600, 600],
                        say=f'{x[1]}, down to {money(x[4])} at {x[5]} Home Depot stores. Regular {money(x[2])}.') for x in sorted(load('d-drops.json').get('items', []), key=lambda x: x[4] / x[2]) if x[10] == 's']
    shop = load('d-stores.js', r'const STORES=(\{.*\});').get('online', [])
    out['online'] = [dict(id=x[4], t=x[1], f=money(x[2]), was=money(x[3]), s='online', n=f'At {x[0]}.', u=x[4], shop=1, pic=[x[5], x[7], x[8], x[9], x[10]], say=f'{x[1]}, {money(x[2])} at {x[0]}. Regular {money(x[3])}.')
                     for x in sorted(shop, key=lambda x: x[2] - x[3]) if x[8] == 's']
    gas = [x for x in dis.get('gas', []) if x[2] == 'n' and x[4] > 1 and ok(x)]
    out['gas'] = [dict(id=x[0], t=x[1], f=f'{x[3]}¢ off', s='a gallon', n=f'{x[5]} {x[6]}', u=x[7], say=f'{x[1]}: {x[3]}¢ off a gallon for new members, on {x[4]} fill-ups. That is {money(x[3] * x[4] * 12)} if you buy 12 gallons each time.')
                  for x in best(gas)]
    # any company's offer for new members can take this place, not only a gas station's
    join = [dict(id=x[0], t=x[1], f=x[3], s='for new members', n=f'{x[4]} {x[5]}', u=x[8], say=f'{x[1]}, for new members: {low(x[3])}. {x[4]} {x[5]}') for x in dis.get('join', []) if x[7] in ('for members', 'for new customers') and ok(x)]
    out['gas'] = sorted(join + out['gas'], key=lambda x: -score.get(x['id'], 0))
    out['card'] = [dict(id=x[0], t=x[1], f=x[3], s=x[4], n=f'No annual fee. Interest is {x[6]}, so pay it off every month.', u=x[7], say=f'{x[1]}: {x[3]} back {x[4]}. No annual fee. Interest is {x[6]}, so pay it off every month.')
                   for x in best([x for x in dis.get('cards', []) if x[2] == 'b' and x[6] and x[3].startswith('$') and ok(x)])]
    trials = [x for x in dis.get('free', []) if x[2] == 't' and ok(x)]
    out['trial'] = [dict(id=x[0], t=x[1], f='Free', s=f'for {x[3]}', n=f'{x[4]} {x[5]}', u=x[6], say=f'{x[1]}, free for {x[3]}. {x[4]} {x[5]}') for x in best(trials)]
    when = lambda x: ' and '.join(DAY[int(d)] for d in sorted(x[2], key=lambda d: (int(d) - 1) % 7))
    out['day'] = [dict(id=x[0], t=x[1], f=x[4], s=f'on {when(x)}', n=f'{x[5]} {x[6]}', u=x[7], say=f'{x[1]} on {when(x)}: {x[4] if x[4][0] in "$0123456789" else low(x[4])}. {x[5]} {x[6]}')
                  for x in best([x for x in dis.get('days', []) if not x[3] and re.match(r'\d|Free', x[4]) and ok(x)])]
    out['free'] = [dict(id=x[0], t=x[1], f='Free', s=low(x[3]), n=f'{x[4]} {x[5]}', u=x[6], say=f'{x[1]}: {low(x[3])}, free. {x[4]} {x[5]}') for x in best([x for x in dis.get('free', []) if x[2] in 'kf' and ok(x)])]
    food = [x for x in load('d-groceries.json').get('items', []) if x[3] >= str(HERE) and x[5] and x[4] < x[5] * .95 and os.path.exists(at('img/food', x[0] + '.webp'))]
    out['food'] = [dict(id=x[0], t=x[1], f=money(x[4]), s=x[2].split(',')[0], n=f'The average in this week’s store ads. {round((1 - x[4] / x[5]) * 100)}% less than last year.', u='#/groceries', art=f'img/food/{x[0]}.webp',
                        say=f'{x[1]}, {money(x[4])} {x[2]}, on average in this week’s store ads. That is {round((1 - x[4] / x[5]) * 100)}% less than last year.') for x in sorted(food, key=lambda x: x[4] / x[5])]
    return out


ORDER = ['clearance', 'gas', 'trial', 'food', 'card', 'online', 'day', 'drop', 'clearance2', 'free']


def lately(old):
    """What was picked in the last four weeks, and when."""
    was = {i: w for i, w in old.get('lately', {}).items() if w >= str(MONDAY - dt.timedelta(days=28))}
    return was | ({x['id']: old['week'] for x in old.get('items', [])} if old.get('week', str(MONDAY)) != str(MONDAY) else {})


def choose(src, old):
    same = {x['k']: x['id'] for x in old.get('items', [])} if old.get('week') == str(MONDAY) else {}
    got, used, depts, was = {}, set(), set(), lately(old)
    for k in sorted(ORDER, key=lambda k: k not in same):  # this week's picks first, so a new one cannot take their place
        l = [x for x in src.get(k, []) if x['t'] not in used and not (k == 'clearance2' and x['dept'] in depts and x['id'] != same.get(k))]
        l.sort(key=lambda x: was.get(x['id'], ''))
        x = next((x for x in l if x['id'] == same.get(k)), l[0] if l else None)
        if x:
            got[k] = {'k': k, **x}
            used.add(x['t'])
            depts.add(x.get('dept'))
    for x in got.values():
        x.pop('dept', None)
    return [got[k] for k in ORDER if k in got]


def font(px, weight=850, width=100):
    f = ImageFont.truetype(at('fonts/archivo-latin-subset.woff2'), px)
    f.set_variation_by_axes([weight, width])
    return f


def fit(d, text, most, px, weight=800, width=96, least=20):
    while px > least and d.textlength(text, font=font(px, weight, width)) > most:
        px -= 1
    return font(px, weight, width)


def product(x, w, h):
    """The product with its white background made see-through, the way the site does it."""
    pic, box, mode, *_ = x['pic']
    b = urllib.request.urlopen(urllib.request.Request((SHOP if x.get('shop') else HD) % pic, headers={'User-Agent': 'Mozilla/5.0 (compatible; feed reader)'}), timeout=25).read()
    im = Image.open(io.BytesIO(b)).convert('RGB')
    k = im.width / x['pic'][3]
    im = im.crop([round(v * k) for v in (box[0], box[1], box[0] + box[2], box[1] + box[3])])
    r, g, c = im.split()
    ink = Image.merge('RGB', (r, g, c)).convert('RGB')
    a = Image.new('L', im.size)
    a.putdata([max(0, min(255, round(14.75 * 255 - 5 * (p + q + s)))) for p, q, s in zip(r.tobytes(), g.tobytes(), c.tobytes())])
    ink.putalpha(a)
    s = min(w / im.width, h / im.height)
    return ink.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def logo(d, x, y, px, ink):
    f = font(px, 800, 100)
    d.text((x, y), 'SavingsFor', font=f, fill=ink, anchor='ls')
    x += d.textlength('SavingsFor', font=f) + px * .14
    w, h = px * .56, px * .96
    d.rounded_rectangle((x, y - h * .84, x + w, y + h * .16), px * .11, fill=YELLOW)
    d.ellipse((x + w / 2 - px * .15, y - px * .13, x + w / 2 + px * .15, y + px * .17 - px * .02), fill=BLACK)
    x += w + px * .12
    d.text((x, y), 'Me', font=f, fill=ink, anchor='ls')


def span():
    a, b = MONDAY, MONDAY + dt.timedelta(days=6)
    return f'{a:%B} {a.day} to ' + (f'{b.day}' if a.month == b.month else f'{b:%B} {b.day}')


def tag(im, x, y, w, item):
    """The hanging price tag from the site: the only big yellow thing in either picture. Returns its height."""
    low, c = item['s'] == 'as low as', re.fullmatch(r'\$([\d,]+)(\.\d\d)?', item['f'])
    was = item.get('was') or ''
    cut = c and re.fullmatch(r'\$[\d,]+(\.\d\d)?', was) and int((1 - float(item['f'][1:].replace(',', '')) / float(was[1:].replace(',', ''))) * 100)
    k = w / 200
    h = round((232 if was else 170) * k)
    t = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(t)
    d.rounded_rectangle((0, 0, w - 1, h - 1), round(12 * k), fill=YELLOW)
    d.ellipse((w / 2 - 10 * k, 14 * k, w / 2 + 10 * k, 34 * k), fill=BLACK)
    if low or not c:
        d.text((w / 2, 62 * k), item['s'], font=fit(d, item['s'], w - 24 * k, round(24 * k), 700, 98, 12), fill=BLACK, anchor='mm')
    d.text((w / 2, 112 * k), item['f'], font=fit(d, item['f'], w - 26 * k, round(66 * k), 860, 84), fill=BLACK, anchor='mm')
    if was:
        f = font(round(25 * k), 600, 98)
        d.text((w / 2, 163 * k), was, font=f, fill=BLACK, anchor='mm')
        n = d.textlength(was, font=f) / 2 + 3 * k
        d.line((w / 2 - n, 164 * k, w / 2 + n, 164 * k), fill=BLACK, width=max(2, round(2.4 * k)))
    if cut:
        d.rounded_rectangle((0, h - 46 * k, w - 1, h - 1), round(8 * k), fill=BLACK, corners=(False, False, True, True))
        d.text((w / 2, h - 23 * k), f'{cut}% off', font=font(round(27 * k), 780, 100), fill=YELLOW, anchor='mm')
    t = t.rotate(-3, Image.BICUBIC, expand=True)
    shade = Image.new('RGBA', im.size)
    shade.paste((20, 25, 30, 70), (x, y + round(5 * k)), t.getchannel('A'))
    im.paste(Image.alpha_composite(im.convert('RGBA'), shade.filter(ImageFilter.GaussianBlur(7 * k))).convert('RGB'))
    im.paste(t, (x, y), t)
    return h


def draw(items):
    """The link preview, 1200 by 630, and the post, 1080 by 1350. White, with one yellow tag, like the section on the site."""
    items = [{**x, 't': drawn(x['t']), 'f': drawn(x['f']), 's': drawn(x['s']), 'n': drawn(x['n'])} for x in items]
    first = items[0]
    # the link preview: one thing, seen from across the room
    im = Image.new('RGB', (1200, 630), 'white')
    d = ImageDraw.Draw(im)
    d.rectangle((660, 0, 1200, 392), fill=SOFT)
    d.rectangle((660, 336, 1200, 392), fill=FLOOR)
    p = product(first, 480, 326)
    im.paste(p, (930 - p.width // 2, 374 - p.height), p)
    d.rectangle((660, 392, 1200, 403), fill=BLACK)
    y = 158
    for line in ('Ten ways', 'to spend less', 'this week'):
        d.text((56, y), line, font=font(86, 880, 90), fill=BLACK, anchor='ls')
        y += 88
    d.text((60, y - 26), span(), font=font(31, 600, 100), fill=MUTE, anchor='ls')
    logo(d, 56, 566, 46, BLACK)
    name, rows = first['t'].split(), ['']
    f = font(31, 720, 98)
    for word in name:
        if rows[-1] and d.textlength(rows[-1] + ' ' + word, font=f) > 280:
            rows.append('')
        rows[-1] = (rows[-1] + ' ' + word).strip()
    for n, line in enumerate(rows[:3]):
        d.text((664, 452 + n * 38), line, font=f, fill=BLACK, anchor='ls')
    d.text((664, 452 + min(3, len(rows)) * 38), 'and nine more', font=font(27, 500, 100), fill=MUTE, anchor='ls')
    tag(im, 962, 382, 190, first)
    card = im
    # the post: a list you can read without opening anything
    im = Image.new('RGB', (1080, 1350), 'white')
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1080, 330), fill=SOFT)
    d.rectangle((0, 282, 1080, 330), fill=FLOOR)
    d.text((52, 122), 'Ten ways to', font=font(92, 880, 92), fill=BLACK, anchor='ls')
    d.text((52, 208), 'spend less', font=font(92, 880, 92), fill=BLACK, anchor='ls')
    d.text((56, 258), span(), font=font(33, 600, 100), fill=MUTE, anchor='ls')
    p = product(first, 440, 282)
    im.paste(p, (1040 - p.width, 314 - p.height), p)
    d.rectangle((0, 330, 1080, 341), fill=BLACK)
    y, top = 341, 184
    rows = (1350 - 96 - y - top) / (len(items) - 1)
    where = {'clearance': 'Home Depot clearance', 'clearance2': 'Home Depot clearance', 'drop': 'Home Depot, just marked down', 'gas': 'Gas, for new members' if '¢' in ''.join(x['f'] for x in items if x['k'] == 'gas') else '', 'trial': 'Free trial', 'food': 'Average grocery ad price', 'card': 'Cash back card, no annual fee', 'day': 'Every week', 'free': 'Free for good'}
    for n, x in enumerate(items, 1):
        tall = top if n == 1 else rows
        mid = y + tall / 2 + (6 if n == 1 else 0)
        if n > 1:
            d.line((52, y, 1028, y), fill=LINE, width=2)
        d.text((52, mid), str(n), font=font(96 if n == 1 else 50, 880, 88), fill=BLACK, anchor='lm')
        if n == 1:
            right, ink = 240, 42
        else:
            ff = fit(d, x['f'], 260, 48, 880, 88)
            sf = fit(d, x['s'], 380, 22, 600, 96, 15)
            d.text((1028, mid - (0 if not x['s'] else 12)), x['f'], font=ff, fill=BLACK, anchor='rm')
            d.text((1028, mid + 25), x['s'], font=sf, fill=MUTE, anchor='rm')
            right, ink = max(d.textlength(x['f'], font=ff), d.textlength(x['s'], font=sf)), 35
        d.text((132, mid - (18 if n == 1 else 13)), x['t'], font=fit(d, x['t'], 976 - 80 - 28 - right, ink), fill=BLACK, anchor='lm')
        d.text((132, mid + (25 if n == 1 else 23)), where.get(x['k']) or x['n'].rstrip('.'), font=font(28 if n == 1 else 23, 500, 100), fill=MUTE, anchor='lm')
        y += tall
    tag(im, 862, 320, 164, first)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 1254, 1080, 1350), fill=BLACK)
    logo(d, 52, 1318, 46, 'white')
    d.text((1028, 1316), 'Links: savingsfor.me/week', font=font(30, 600, 100), fill='white', anchor='rs')
    os.makedirs(at('week'), exist_ok=True)
    for old in glob.glob(at('week', '*.jpg')):
        if os.path.basename(old)[:10] < str(MONDAY - dt.timedelta(days=21)):
            os.remove(old)
    card.save(at('week', f'{MONDAY}.jpg'), quality=86, optimize=True, progressive=True)
    im.save(at('week', f'{MONDAY}-post.jpg'), quality=88, optimize=True, progressive=True)


def post(items):
    return f'Ten ways to spend less, {span()}.\n\n' + '\n'.join(f'{n}. {x["say"]}' for n, x in enumerate(items, 1)) + '\n\nEvery link is on savingsfor.me/week'


def door(items):
    """What Facebook reads when someone shares the address. People go straight on to the page."""
    e, short = html.escape, '. '.join(f'{x["t"]}, {x["f"]}' for x in items[:3])
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>Ten ways to spend less, {e(span())}</title><meta name="description" content="{e(short)}. And seven more.">
<meta property="og:type" content="article"><meta property="og:site_name" content="SavingsFor.me"><meta property="og:url" content="https://savingsfor.me/week/"><meta property="og:title" content="Ten ways to spend less this week"><meta property="og:description" content="{e(short)}. And seven more."><meta property="og:image" content="https://savingsfor.me/week/{MONDAY}.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../img/icon.svg" type="image/svg+xml"><script>location.replace('../#/week')</script></head><body><p><a href="../#/week">Ten ways to spend less this week</a></p></body></html>
'''


def main():
    old = load('d-week.json')
    items = choose(sources(), old)
    if len(items) < 7:
        raise ValueError(f'only {len(items)} picks')
    seen = lambda l: [(x['k'], x['id'], x['f']) for x in l]
    if '--draw' in sys.argv or old.get('week') != str(MONDAY) or seen(old['items']) != seen(items) or not os.path.exists(at('week', f'{MONDAY}.jpg')):
        draw(items)
        open(at('week/index.html'), 'w').write(door(items))
    text = post(items)
    for x in items:
        x.pop('say')
    if re.search(r'penny|dealnews|slickdeals', text, re.I):
        raise ValueError('a pick that must not be shared')
    J = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    open(at('d-week.json'), 'w').write('{"made":' + J(f'{NOW:%Y-%m-%dT%H:%MZ}') + f',"week":"{MONDAY}","lately":' + J(lately(old)) + ',"post":' + J(text) + ',"items":[\n' + ',\n'.join(map(J, items)) + '\n]}\n')
    print(text)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        sys.exit(f'kept the old top ten: {type(e).__name__} {e}')
