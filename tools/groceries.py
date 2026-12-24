#!/usr/bin/env python3
"""Rebuild d-groceries.json: what grocery ads charge this week, by region.

Every week the US Department of Agriculture reads the ads of about 25,000 grocery stores and publishes the prices. The
reports are public. For each food below this keeps the average advertised price in each region, the lowest one, and the
average across the country now and in the same week last year. They do not say which store an ad came from.

  python3 tools/groceries.py [--dir folder]   read the PDFs from a folder instead of downloading them

The old file stays when a report looks wrong, and the page hides prices once their ads have ended.
"""
import argparse, collections, datetime as dt, io, json, os, re, sys, time, urllib.request
from pypdf import PdfReader

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'd-groceries.json')
SITE = 'https://www.ams.usda.gov/mnreports/'
AREAS = ['NORTHEAST', 'SOUTHEAST', 'MIDWEST', 'SOUTH CENTRAL', 'SOUTHWEST', 'NORTHWEST', 'ALASKA', 'HAWAII']
TODAY = dt.datetime.now(dt.timezone.utc).date()
# id, name, size, report, and which lines of it count
FOOD = [
    ('eggs', 'Eggs', 'a dozen, large', 'ams_2757', r'Large (?:White|Brown), 12 +(?:Conventional|Cage-Free) +Fresh '),
    ('chicken', 'Chicken breast', 'a pound, boneless', 'ams_2756', r'Breast, Boneless/Skinless, (?:Regular|Value) +(?:Conventional|Antibiotic Free) +Fresh '),
    ('beef', 'Ground beef', 'a pound, 80% lean', 'ams_3228', r'Ground Beef 80-89%, \d-\d Lbs +Conventional +Fresh '),
    ('chops', 'Pork chops', 'a pound, boneless', 'ams_2868', r'Loin Chops, Boneless, (?:Regular|Value) +Conventional +Fresh '),
    ('milk', 'Milk', 'a gallon', 'dybretail', r'^Milk +All Fat Tests +Gallon '),
    ('butter', 'Butter', 'a pound', 'dybretail', r'^Butter +1 lb '),
    ('cheese', 'Shredded cheese', '6 to 8 oz', 'dybretail', r'^Cheese +Natural Varieties +6-8 oz Shred '),
    ('yogurt', 'Greek yogurt', 'a small cup', 'dybretail', r'^Yogurt +Greek +4-6 oz '),
    ('bananas', 'Bananas', 'a pound', 'fvwretail', r'^Bananas +per lb '),
    ('apples', 'Gala apples', 'a pound', 'fvwretail', r'^Apples +Gala/Royal Gala +per lb '),
    ('mandarins', 'Mandarins', 'a 3 lb bag', 'fvwretail', r'^Tangerines/Man(?:darins)? +3 lb bag '),
    ('oranges', 'Navel oranges', 'a 4 lb bag', 'fvwretail', r'^Oranges +Navel +4 lb bag '),
    ('grapes', 'Red grapes', 'a pound', 'fvwretail', r'^Grapes +Red Seedless +per lb '),
    ('strawberries', 'Strawberries', 'a 1 lb box', 'fvwretail', r'^Strawberries +1 lb package '),
    ('blueberries', 'Blueberries', 'a pint', 'fvwretail', r'^Blueberries +1 pint \(11-12 oz\)? '),
    ('avocados', 'Avocados', 'each', 'fvwretail', r'^Avocados +Hass +each '),
    ('pineapples', 'Pineapple', 'each', 'fvwretail', r'^Pineapples +each '),
    ('potatoes', 'Russet potatoes', 'a 5 lb bag', 'fvwretail', r'^Potatoes +RUSSET +5 lb bag '),
    ('sweet', 'Sweet potatoes', 'a pound', 'fvwretail', r'^Sweet Potatoes +per lb '),
    ('onions', 'Yellow onions', 'a 3 lb bag', 'fvwretail', r'^Onions, Dry +YELLOW +3 lb bag '),
    ('broccoli', 'Broccoli', 'a pound', 'fvwretail', r'^Broccoli +(?:CROWNS? +|CROWN CUT +)?per lb '),
    ('carrots', 'Carrots', 'a 1 lb bag', 'fvwretail', r'^Carrots +1 lb (?:film )?bag '),
    ('celery', 'Celery', 'each', 'fvwretail', r'^Celery +each '),
    ('tomatoes', 'Grape tomatoes', 'a pint', 'fvwretail', r'^Tomatoes +GRAPE TYPE +1 pint package '),
    ('lettuce', 'Romaine lettuce', 'each', 'fvwretail', r'^Lettuce +Romaine +each '),
]
PRICE = r'\d+\.\d\d'


def text(report, folder):
    raw = open(os.path.join(folder, report + '.pdf'), 'rb').read() if folder else urllib.request.urlopen(
        urllib.request.Request(f'{SITE}{report}.pdf', headers={'User-Agent': 'Mozilla/5.0 (compatible; feed reader)'}), timeout=40).read()
    return '\f'.join(p.extract_text(extraction_mode='layout') for p in PdfReader(io.BytesIO(raw)).pages)


def ends(t):
    """The first and last day the ads in a report run out."""
    m = re.search(r'period\s+of\s+(\d\d/\d\d/\d{4})\s+to\s+(\d\d/\d\d/\d{4})', t)
    return [dt.datetime.strptime(d, '%m/%d/%Y').date() for d in m.groups()]


def mean(l):
    """Average of [stores, price, lowest], each counted by how many stores advertise it."""
    n = sum(x[0] for x in l)
    return [round(100 * sum(x[0] * x[1] for x in l) / n), min(round(100 * x[2]) for x in l), n] if n else None


def rows(t, want):
    """{'now': [...], 'was': [...], area: [...]} for the lines that match, as [stores, price, lowest]."""
    got, area, columns, years, organic = collections.defaultdict(list), None, [], [], False
    for line in re.split(r'[\n\f]', t):
        if re.search(r'ORGANIC (?:SUMMARY|DETAILS|DAIRY)', line) and 'NON' not in line:
            organic = True
        elif re.search(r'CONVENTIONAL (?:SUMMARY|DETAILS|DAIRY)', line):
            organic, columns = False, []
        heads = [(m.start(), m.end(), m[1]) for m in re.finditer(r'(%s) U\.S\.' % '|'.join(AREAS), line)]
        if heads and not re.search(r'[a-z]{4}', line):
            columns = heads
            continue
        m = re.match(r'(%s)(?: REGION)? \(' % '|'.join(AREAS), line.strip())
        if m:
            area, columns = m[1], []
            continue
        # the national tables: this week, last week, last year
        m = re.search(r'THIS (?:WEEK|PERIOD) +(LAST WEEK) +(LAST YEAR)|\bCW +CW +(PW +PW) +(PY +PY)', line)
        if m:
            k = 1 if m[1] else 3
            first = m.start() + (6 if m[1] else 7)
            area, columns, years = None, [], [first, (m.start(k) + m.end(k)) / 2, (m.start(k + 1) + m.end(k + 1)) / 2]
            continue
        m = re.search(want, line)
        if not m or organic:
            continue
        rest, at = line[m.end():], m.end()
        if columns:
            # three regions side by side: [range] ads average [% local]
            for c in re.finditer(r'(%s)(?: - (%s))?\s+([\d,]+)\s+(%s)' % (PRICE, PRICE, PRICE), rest):
                mid = at + (c.start() + c.end()) / 2
                who = min(columns, key=lambda h: abs((h[0] + h[1]) / 2 - mid))[2]
                got[who].append([int(c[3].replace(',', '')), float(c[4]), float(c[1])])
        elif area:
            c = re.search(r'([\d,]+)\s+(%s)\s*-\s*(%s)\s+(%s)' % (PRICE, PRICE, PRICE), rest)
            if c:
                got[area].append([int(c[1].replace(',', '')), float(c[4]), float(c[2])])
        else:
            # an empty pair leaves a gap, so the place on the line says which week it is
            for c in re.finditer(r'([\d,]+)\s+(%s)' % PRICE, rest):
                mid = at + (c.start() + c.end()) / 2
                k = min(range(3), key=lambda n: abs(years[n] - mid)) if years else 1
                if k != 1:
                    got['was' if k else 'now'].append([int(c[1].replace(',', '')), float(c[2]), float(c[2])])
    return got


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--dir')
    a.add_argument('--if-older', type=float, default=0, help='hours')
    a = a.parse_args()
    old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    if a.if_older and old and time.time() - dt.datetime.fromisoformat(old['made'].replace('Z', '+00:00')).timestamp() < a.if_older * 3600:
        return print('fresh enough')
    docs, last = {}, {}
    for r in dict.fromkeys(f[3] for f in FOOD):
        try:
            docs[r] = text(r, a.dir)
            last[r] = ends(docs[r])
        except Exception as e:
            print('no report:', r, type(e).__name__, e, file=sys.stderr)
    items = []
    for id, name, size, r, want in FOOD:
        if r not in last or last[r][1] < TODAY - dt.timedelta(1):
            continue
        g = rows(docs[r], want)
        now, was, *areas = (mean(g[k]) for k in ['now', 'was', *AREAS])
        if not now or now[2] < 300 or sum(x is not None for x in areas) < 2:
            print('left out:', id, now, areas, file=sys.stderr)
            continue
        # a region far from the country's average means a line was misread
        areas = [x if x and x[2] >= 20 and now[0] / 3 < x[0] < now[0] * 3 and x[1] <= x[0] else None for x in areas]
        items.append([id, name, size, f'{last[r][1]:%Y-%m-%d}', now[0], was[0] if was and was[2] >= 300 and was[0] < now[0] * 4 else 0, [x and x[:2] for x in areas]])
    if len(items) < 8:
        sys.exit(f'kept the old file: only {len(items)} foods')
    J = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    open(OUT, 'w').write('{"made":' + J(f'{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%MZ}') + ',"areas":' + J([x.title() for x in AREAS]) + ',"items":[\n' + ',\n'.join(map(J, items)) + '\n]}\n')
    print(len(items), 'foods', os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
