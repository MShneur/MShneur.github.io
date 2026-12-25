#!/usr/bin/env python3
"""Rebuild d-deals.js, the deal list the site shows, from the public clearance list on Penny Clearance.

Picks the items, sorts them into departments, tidies the names and measures where the product sits in
its photo. The page does the rest: it hides the white around a product, so no photo is copied or edited.
Item numbers and store lists stay out of the result. If anything looks wrong, the old list is kept.

  python3 tools/deals.py [--feed file.json] [--photos folder]
"""
import argparse, collections, concurrent.futures as cf, datetime as dt, io, json, math, os, re, sys, urllib.request
import words
from PIL import Image, ImageChops, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'd-deals.js')
FEED = 'https://penny.mstep.org/data/hd-clearance.json'
PHOTO = 'https://images.thdstatic.com/productImages/%s/svn/item-64_600.jpg'
PER_DEPT, MIN_STORES, FEW_STORES, MIN_REGULAR = 9, 60, 15, 799  # few-store items only fill gaps
KNOWN = json.load(open(os.path.join(HERE, 'names.json')))  # photo id: [name, department, short label], written by a person
ABOUT = words.load(os.path.join(HERE, '..', 'text', 'about.txt'))
FEW_ITEMS = 12  # a department with fewer products than this is a type under More

# Only products whose name ends in one of these are picked for the front page, because there are thousands to choose from
# and these read well on a shelf. Longer names count first, so "grill cover" wins over "cover".
NOUNS = """
    christmas doormat, christmas tree, christmas lights, wreath, garland, ornaments, ornament set, nutcracker, tree skirt, tree topper, stocking,
    inflatable, holiday doormat, grill cover, griddle cover, smoker cover, pellet grill, charcoal grill, gas grill, grill, smoker, griddle, pizza oven,
    bbq pellets, wood pellets, charcoal, burger kit, griddle kit, grill brush, grill tool set, grill grates, grill mat, chicken roaster, meat thermometer,
    pizza stone, pizza peel, lawn mower, mower, leaf blower, blower, blower attachment, trimmer attachment, string trimmer, hedge trimmer, trimmer,
    chainsaw, pole saw, pressure washer, edger, snow blower, snow thrower, tiller, cultivator, power cleaner, mower blades, mower blade, chainsaw chain,
    surface cleaner, generator, light bulbs, light bulb, led bulb, led bulbs, bulb, string lights, chandelier, pendant light, pendant, wall sconce,
    sconce, table lamp, floor lamp, desk lamp, lamp, night light, flush mount light, flush mount, ceiling light, vanity light, light strip, strip light,
    strip light kit, light strip kit, path lights, landscape lights, lantern, spotlight, flood light, work light, recessed lights, recessed light, surge
    protector, smart plug, kitchen faucet, bathroom faucet, bar faucet, tub faucet, faucet, shower head, showerhead, hand shower, handheld shower, shower
    system, bidet, bidet seat, bidet attachment, towel bar, towel ring, towel rack, soap dispenser, shower caddy, toilet paper holder, robe hook, bath
    mat, shower curtain, grab bar, medicine cabinet, toilet seat, planter, planter box, planters, flower pot, garden bed, raised bed, garden hose, hose,
    hose reel, hose nozzle, sprinkler, watering wand, watering can, pruner, pruners, loppers, lopper, lawn food, grass seed, plant food, potting mix, fire
    pit, bird feeder, hummingbird feeder, bird bath, patio umbrella, umbrella base, adirondack chair, shovel, rake, trellis, wheelbarrow, garden stool,
    plant stand, spreader, sprayer, drill kit, drill, drill bit set, bit set, drill/driver, impact driver, impact wrench, circular saw, miter saw, table
    saw, jig saw, jigsaw, reciprocating saw, band saw, bandsaw, hacksaw, hand saw, sander, angle grinder, die grinder, grinder, wrench, wrench set, socket
    set, ratchet, screwdriver, screwdriver set, pliers, pliers set, hammer, air hammer, brad nailer, nailer, stapler, air compressor, clamp, clamps,
    utility knife, knife set, work gloves, gloves, tool box, toolbox, tool bag, tool set, tool kit, tool belt, tool chest, tool backpack, battery,
    batteries, battery charger, charger, flashlight, headlamp, tape measure, laser level, level, multi-tool, floor jack, jump starter, router, planer,
    heat gun, combo kit, wet/dry vac, workbench, ladder, step stool, stud finder, cut-off tool, safety glasses, vacuum, stick vacuum, robot vacuum,
    microwave, air fryer, toaster oven, coffee maker, blender, kettle, mini fridge, fan, tower fan, box fan, ceiling fan, floor fan, fan kit, heater,
    space heater, humidifier, dehumidifier, air purifier, pet bed, dog bed, tote, storage tote, storage bin, storage bins, shelving unit, storage rack,
    power scrubber, scrubber, spin mop, mop, throw blanket, pillow, accent chair, office chair, folding chair, chair, desk, bench, bookcase, nightstand,
    video doorbell, security camera, thermostat, trash can, cooler, wall mirror, mirror, wall clock, clock, smart lock, door mat, doormat, storage
    cabinet, garage cabinet, wall cabinet, wall shelf, floating shelf, bookshelf, shoe rack, closet system, spray paint, wood stain, paint roller, paint
    sprayer, paint brush, brush set, range hood, ice maker, dishwasher, refrigerator, freezer, washer, dryer, laundry detergent, fabric softener, dish
    soap, air freshener, all-purpose cleaner, cleaner, sponge, sponges, paper towels, trash bags, push broom, broom, area rug, rug, rug runner, stair treads, speaker,
    bluetooth speaker, phone mount, charging cable, wall charger, roller shade, cellular shade, blinds, curtain rod, candle, artificial tree, artificial
    plant, kitchen sink, bathroom sink, bar sink, dish rack, bath vanity, vanity, toilet, bathtub, shower door, electric fireplace, fireplace, portable
    air conditioner, air conditioner, evaporative cooler, dining set, patio set, sectional, sofa, loveseat, lounge chair, rocking chair, dining chair,
    patio chair, bar stool, table, side table, coffee table, dining table, patio table, hammock, gazebo, canopy, storage shed, shed, deck box, padlock,
    deadbolt, safe, door lock, motor oil, car vacuum, dolly, hand truck, moving boxes, solar lights, solar light, post light, porch light, bath fan, dog
    house, cat tree, baby gate, reading glasses, sunglasses"""
END = sorted((n.strip() for n in NOUNS.replace('\n', ' ').split(',')), key=lambda n: -len(n))
# The departments with picks on the front page. All the others are in the clearance list.
FRONT = ['Holiday', 'Tools', 'Outdoor power', 'Patio and grills', 'Garden', 'Appliances', 'Kitchen', 'Bath', 'Lighting and fans',
         'Decor and furniture', 'Storage', 'Cleaning', 'Electronics']
CAPS = {'pro', 'christmas', 'santa', 'halloween', 'american', 'edison', 'bluetooth', 'adirondack', 'alexa', 'google', 'phillips', 'torx', 'wi-fi', 'bbq', 'ii', 'iii', 'usb-c'}
UNIT = r'(?:in|ft|oz|lbs?|gal|qt|cu\. ft|sq\. ft)\b\.?'


def split(text):
    return re.findall(r"[A-Za-z][A-Za-z'-]*", text)


def bound_words(names):
    """Second words of a brand, such as Grip in Firm Grip: nearly always seen after the same first word."""
    after, total = collections.defaultdict(collections.Counter), collections.Counter()
    for n in names:
        w = [x.lower() for x in n.split()]
        for a, b in zip(w, w[1:]):
            total[b] += 1
        if len(w) > 1:
            after[w[1]][w[0]] += 1
    return {(a, w) for w, c in after.items() for a, k in c.most_common(1) if k >= 2 and k >= .8 * total[w]}


SLIPS = {'steell': 'steel', 'charocal': 'charcoal', 'acryclic': 'acrylic', 'pillips': 'phillips', 'sandng': 'sanding', 'nickle': 'nickel'}


def spell(name):
    """The store's own name without trademark signs, and with its known typing slips put right."""
    def fix(m):
        w = SLIPS[m[0].lower()]
        return w.upper() if m[0].isupper() else w.capitalize() if m[0][0].isupper() else w
    return re.sub(r'\b(?:%s)\b' % '|'.join(SLIPS), fix, re.sub(r'[™®©]', '', name).replace('’', "'"), flags=re.I)


def tidy(name, bound, limit=54):
    """(name, what it is), or None when the store's own name is too messy to show."""
    n = spell(name)
    only = re.search(r'tool[- ]only', n, re.I)
    n = re.sub(r'\s*\([^)]*\)?', '', n)
    n = re.split(r'\s+[-–]\s+|\s+with\s+|\s+w/\s*|\s+for\s+|\s+includ\w+\s+|\s+and\s+(?=[A-Z][a-z]+er\b)|,\s+|\s+in\s+(?=[A-Z])', n)[0].strip(' ,.-')
    tail = ''
    for size in (r'^(\d[\d./-]*(?:\s*x\s*\d[\d./-]*)*\s*%s)\s+(?!x\b)(.+)$' % UNIT, r'^()(.+?)\s+(\d[\d./-]*\s*%s)$' % UNIT):
        m = re.match(size, n, re.I)
        if m and not tail:
            n, tail = m[2], ', ' + (m[1] or m[3]).strip()
    if tail and tail[-1] != '.':
        tail += '.'
    low = n.lower()
    end = next((k for k in END if low.endswith(' ' + k)), None)
    if not end or re.search(r'[/"#&]|\bx\b|\d\S*\s+\d', n.replace('/dry', '')) or len(re.findall(r'\d', n)) > 5 or re.match(r'\d', n):
        return None
    w = n.split()
    n = ' '.join(x if i == 0 or not re.fullmatch(r"[A-Z][a-z'-]+(?:-[A-Z][a-z]+)*", x) or x.lower() in CAPS or (i == 1 and (w[0].lower(), x.lower()) in bound) else x.lower() for i, x in enumerate(w))
    if len(n) > limit or len(w) < 2:
        return None
    return n[:1].upper() + n[1:] + tail + (', tool only' if only else ''), end


def label(name, thing=''):
    """The few words that fit on the shelf edge."""
    n = re.sub(r', .*', '', name)
    if len(n) <= 22:
        return n
    thing = thing or next((k for k in END if n.lower().endswith(k)), ' '.join(n.split()[-2:]))
    short = n.split()[0] + ' ' + thing
    short = short if len(short) <= 24 else thing[:1].upper() + thing[1:]
    return re.sub(r'\b(bbq|led)\b', lambda m: m[0].upper(), short)


def blobs(m, N=150):
    g = m.resize((N, N), Image.BILINEAR).point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(3))
    d, out = bytearray(g.tobytes()), []
    for i in range(N * N):
        if not d[i]:
            continue
        d[i] = 0
        q, n, x0, y0, x1, y1 = [i], 0, N, N, 0, 0
        while q:
            j = q.pop()
            y, x = divmod(j, N)
            n += 1
            x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
            for k in ((j - 1) if x else -1, (j + 1) if x < N - 1 else -1, j - N, j + N):
                if 0 <= k < N * N and d[k]:
                    d[k] = 0
                    q.append(k)
        if n > 12:
            out.append((n, x0, y0, x1 + 1, y1 + 1))
    return sorted(out, reverse=True)


def look(im):
    """Where the product is, and how to show it.
    s = stands on a shelf, c = flat item hung from clips, p = photo with its own background, framed.
    clean = one object with no ad text or badge beside it, so it can go on a home shelf."""
    im = im.convert('RGB')
    w, h = im.size
    m = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).convert('L').point(lambda v: 255 if v > 14 else 0)
    px = m.load()
    full = lambda y: sum(px[x, y] > 0 for x in range(0, w, 3)) / (w / 3)
    whole = ('p', [0, 0, w, h], 0)
    if not m.getbbox() or (full(1) > .9 and full(h - 2) > .9):
        return whole
    top = 0
    if full(1) > .9:
        y = int(h * .05)
        while y < h * .45 and full(y) > 0:
            y += 1
        if y >= h * .45:
            return whole
        top = y
    box = m.crop((0, top, w, h)).getbbox()
    if not box:
        return whole
    l, t, r, e = box[0], box[1] + top, box[2], box[3] + top
    if l <= 1 and r >= w - 1:
        ys = range(t, e, 5)
        if sum(px[x, y] > 0 for y in ys for x in (1, w - 2)) / (2 * len(ys)) > .5:
            return 'c', [l, t, r - l, e - t], 0
    if top:
        m.paste(0, (0, 0, w, top))
    P = blobs(m)
    if not P:
        return whole
    big = [p for p in P if p[0] >= P[0][0] * .12]
    small = [p for p in P if p not in big]
    x0, y0, x1, y1 = min(p[1] for p in big), min(p[2] for p in big), max(p[3] for p in big), max(p[4] for p in big)
    inside = [p for p in small if p[1] < x1 and p[3] > x0 and p[2] < y1 and p[4] > y0]
    if small and not inside:  # a badge or sticker well clear of the product: crop to the product
        k = w / 150
        c = m.crop((int(x0 * k), int(y0 * k), int(x1 * k), int(y1 * k))).getbbox()
        l, t, r, e = int(x0 * k) + c[0], int(y0 * k) + c[1], int(x0 * k) + c[2], int(y0 * k) + c[3]
    return 's', [l, t, r - l, e - t], int(len(big) == 1 and not inside)


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (deal list builder)'})
    return urllib.request.urlopen(req, timeout=25).read()


def uuid(p):
    return f'{p[:8]}-{p[8:12]}-{p[12:16]}-{p[16:20]}-{p[20:]}'


def place(name):
    return words.place(re.sub('[™®©]', '', name).strip(), *ABOUT[1:4])


def shelves(feed, today):
    """Every department on the whole list, in shop order: [name, items, a picture, [[type, items], ...]].
    Holiday leads from November to January, and stands before the leftovers in the rest of the year."""
    n, kinds, pic = collections.Counter(), collections.defaultdict(collections.Counter), {}
    for r in (dict(zip(feed['fields'], x)) for x in feed['items']):
        if int(r['lowest_c']) <= 1 or not int(r['lowest_c']) <= int(r['common_c']) < int(r['usual_c']) or len(r['photo'] or '') != 32:
            continue
        d, t = place(r['name'])
        d = KNOWN.get(uuid(r['photo']), (0, d))[1]
        n[d] += 1
        kinds[d][t] += 1
        if int(r['stores']) > pic.get(d, (0,))[0]:
            pic[d] = int(r['stores']), uuid(r['photo'])
    for d in [d for d in n if n[d] < FEW_ITEMS and d not in ('Holiday', 'More')]:
        kinds['More'][d] += n[d]
        n['More'] += n.pop(d)
    order = list(dict.fromkeys(b for b in ABOUT[4].values()))
    if today.month not in (11, 12, 1):
        order.sort(key=lambda d: (d == 'More', d == 'Holiday'))
    return [[d, n[d], pic[d][1], [[t, k] for t, k in kinds[d].most_common() if t and k > 2]] for d in order if n[d] and d in pic]


def choose(feed):
    """The widest and deepest markdowns in each department, without one brand or one kind of thing taking over."""
    rows = [dict(zip(feed['fields'], x)) for x in feed['items']]
    bound = bound_words([r['name'] for r in rows])
    lists = collections.defaultdict(list)
    for r in rows:
        if not r['photo'] or len(r['photo']) != 32:
            continue
        low, now, was, stores = (int(r[k]) for k in ('lowest_c', 'common_c', 'usual_c', 'stores'))
        pic = uuid(r['photo'])
        k = KNOWN.get(pic)
        if low <= 1 or was < MIN_REGULAR or not low <= now < was or stores < FEW_STORES or low * 2 > was:
            continue
        t = (k[0], '') if k else tidy(r['name'], bound)
        if not t:
            continue
        name, thing = t
        dept = k[1] if k else place(r['name'])[0]
        score = (1 - low / was) * math.log10(stores) * (1 + .22 * math.log10(max(was, 1000) / 1000)) * (1.12 if k else 1) - (stores < MIN_STORES)
        lists[dept].append((score, name, (k and k[2]) or label(name, thing), thing or name, dept, low, now, was, stores, r['since'], pic))
    out = []
    for dept in FRONT:
        brand, kind, n = collections.Counter(), collections.Counter(), 0
        for x in sorted(lists[dept], reverse=True):
            first, mats = x[1].split()[0].lower(), 'doormat' in x[1]
            if brand[first] >= 4 or kind[x[3]] >= 2 and not mats:
                continue
            brand[first] += 1
            kind[x[3]] += 1
            out.append(x[:3] + x[4:])
            n += 1
            if n == PER_DEPT + 3:  # three spare, in case a photo cannot be used
                break
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--feed', default=FEED)
    a.add_argument('--photos', help='folder of photos already downloaded, named by photo id')
    a.add_argument('--today', default=dt.date.today().isoformat())
    a = a.parse_args()
    feed = json.loads(get(a.feed) if a.feed.startswith('http') else open(a.feed, 'rb').read())
    age = (dt.date.fromisoformat(a.today) - dt.date.fromisoformat(feed['made'][:10])).days
    if age > int(feed.get('read_within_days', 7)):
        sys.exit(f'kept the old list: the clearance list is {age} days old')

    if len(feed['items']) < 1500:
        sys.exit(f'kept the old list: the clearance list has only {len(feed["items"])} items')

    # Photos already in the list were measured before, so only new ones are downloaded.
    old = {}
    if os.path.exists(OUT):
        old = {r[9]: (r[11], r[10], r[12]) for r in json.loads(re.search(r'items:(\[.*\])\}', open(OUT).read(), re.S)[1])}

    def photo(x):
        if x[-1] in old and not a.photos:
            return old[x[-1]]
        try:
            f = os.path.join(a.photos, x[-1] + '.jpg') if a.photos else ''
            raw = open(f, 'rb').read() if f and os.path.exists(f) else get(PHOTO % x[-1])
            if f and not os.path.exists(f):
                open(f, 'wb').write(raw)
            im = Image.open(io.BytesIO(raw))
            return look(im) if im.size == (600, 600) else None
        except Exception as e:
            print('no photo:', x[1], type(e).__name__, file=sys.stderr)

    picked = choose(feed)
    with cf.ThreadPoolExecutor(8) as pool:
        seen = list(pool.map(photo, picked))
    rows, ids, per = [], set(), collections.Counter()
    for (_, name, lab, dept, low, now, was, stores, since, pic), p in zip(picked, seen):
        if not p or per[dept] >= PER_DEPT:
            continue
        i = re.sub(r'[^a-z0-9]+', '-', name.lower().replace("'", '').replace('.', '')).strip('-')[:48].strip('-')
        if i in ids:
            continue
        ids.add(i)
        per[dept] += 1
        d = dt.date.fromisoformat(since)
        rows.append([i, name, dept, low, now, was, stores, f'{d:%b} {d.day}', since, pic, p[1], p[0], p[2], lab])
    if len(rows) < 40 or len([d for d in per.values() if d >= 4]) < 5 or sum(r[11] == 's' for r in rows) < 25:
        sys.exit(f'kept the old list: only {len(rows)} usable items ({dict(per)})')
    J = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    text = ('// Made by tools/deals.py. Do not edit by hand.\n'
            f'const DEALS={{made:{J(feed["made"][:10])},total:{int(feed["counts"]["items"])},depts:{J(shelves(feed, dt.date.fromisoformat(a.today)))},items:[\n' + ',\n'.join(map(J, rows)) + '\n]};\n')
    if re.search(r'"\d{9,}"|@[a-z]+\.', text):
        sys.exit('kept the old list: it held something that looks like an item number or an address')
    open(OUT, 'w').write(text)
    print(len(rows), 'items', dict(per), len(text) // 1024, 'KB,', sum(x[-1] not in old for x in picked), 'new photos')


if __name__ == '__main__':
    main()
