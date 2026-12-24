#!/usr/bin/env python3
"""Rebuild d-recalls.json from the two official US recall lists that allow automatic reading:
household products from CPSC, and food and over-the-counter care products from FDA.

Repeated notices for one recall are joined. Hospital, prescription and wholesale-only notices are left out.
Meat and poultry notices come from USDA, which does not allow automatic reading; the page links there instead.

  python3 tools/recalls.py [--cpsc file --food file --drug file]
"""
import argparse, collections, datetime as dt, html, json, os, re, sys, urllib.parse
from deals import get

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'd-recalls.json')
CPSC = 'https://www.saferproducts.gov/RestWebServices/Recall?format=json&RecallDateStart='
FDA = 'https://api.fda.gov/%s/enforcement.json?limit=1000&skip=%d&search=' 
SHOPS = ['Amazon', 'Walmart', 'Target', 'Home Depot', "Lowe's", 'Costco', 'Best Buy', "Sam's Club", 'Temu', 'Shein', 'TikTok Shop', 'eBay', 'Wayfair', 'TJ Maxx', 'Marshalls', 'HomeGoods', 'Ross', 'Burlington',
         'Five Below', 'Dollar General', 'Dollar Tree', 'Kohl\'s', 'Macy\'s', 'Ace Hardware', 'Menards', 'Tractor Supply', 'IKEA', 'Whole Foods', 'Trader Joe\'s', 'Kroger', 'Aldi', 'ShopRite', 'Safeway', 'Publix', 'Wegmans', 'CVS', 'Walgreens']
WHOLESALE = re.compile(r'\brx only|injection|injectable|\bvials?\b|\biv\b|intravenous|compounded|for institutional|food ?service|\bbulk\b|\bsysco\b|\bdrum\b|\btote\b|\b\d+ ?(?:gal|gallon)s?\b.{0,12}(?:jug|pail|bucket)|item (?:#|number|no)|\b(?:tablets|capsules),? usp|\binhalation\b|\bprep\b|chloraprep|\bd/r\b|\b\d+ units\b|\bmdv\b|pharmacy|\bsex|male enhancement|\brhino\b|libido|sildenafil|tadalafil', re.I)


def clean(t):
    return re.sub(r'\s+', ' ', html.unescape(t or '')).strip()


def cut(t, n):
    t = clean(t)
    return t if len(t) <= n else t[:n].rsplit(' ', 1)[0].rstrip(' ,.;:-(') + '…'


def barcodes(text):
    """Numbers printed as a UPC or EAN whose check digit is right, all written with 13 digits."""
    out = set()
    for m in re.finditer(r'(?<![\d-])\d(?:[ -]?\d){11,13}(?![\d-]|\s?\d)', text or ''):
        d = re.sub(r'\D', '', m[0])
        if len(d) == 14:
            if d[:2] != '00':  # a case code, not what is on the package
                continue
            d = d[1:]
        d = d.zfill(13)
        if len(set(d)) > 3 and (sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(d[:12])) + int(d[12])) % 10 == 0:
            out.add(d)
    return sorted(out)


def shops(text):
    t = clean(text).lower().replace('’', "'")
    return [s for s in SHOPS if re.search(r'(?<![a-z])' + re.escape(s.lower()) + r'(?![a-z])', t)]


def products(rows):
    out = []
    for r in rows:
        name = '; '.join(dict.fromkeys(clean(p.get('Name')) for p in r.get('Products') or [] if p.get('Name')))
        name = re.sub(r'^.{2,60}? Recalls? (?=[A-Z0-9])', '', name)
        title, url = clean(r.get('Title')), r.get('URL') or ''
        if not name or not re.match(r'https://(www\.)?cpsc\.gov/', url):
            continue
        why = re.search(r'\b(?:due to|because of)\s+(?:an? |the )?(?:serious )?(.+?)(?:;|$)', title, re.I)
        why = re.sub(r'^risks? of (?:serious )?', '', why[1], flags=re.I) if why else ''
        why = re.sub(r'\s+Hazards?$', '', why, flags=re.I)
        why = re.sub(r'^(?:injury(?:,? (?:or|and) death)?|death)(?: from)? ', '', why, flags=re.I)
        fix = [clean(o.get('Option')) for o in r.get('RemedyOptions') or []]
        fix = [f for f in dict.fromkeys(fix) if f in ('Refund', 'Replace', 'Repair', 'Dispose', 'New Instructions')]
        text = ' '.join([clean(p.get('Description')) for p in r.get('Products') or []] + [clean(r.get('Description'))])
        kind = '; '.join(dict.fromkeys(clean(p.get('Type')) for p in r.get('Products') or [] if p.get('Type')))
        codes = sorted({c for u in r.get('ProductUPCs') or [] for c in barcodes(u.get('UPC'))} | set(barcodes(text)))
        sold = shops(' '.join(clean(x.get('Name')) for x in r.get('Retailers') or []) + ' ' + clean(r.get('SoldAtLabel')))
        out.append(['c', r['RecallDate'][:10], cut(name, 110), cut(why, 90), url.replace('https://cpsc.gov', 'https://www.cpsc.gov'), codes, sold[:4], '/'.join(fix).lower(), cut(kind, 60)])
    return out


def food(rows, kind):
    groups = collections.OrderedDict()
    for r in rows:
        if r.get('status') != 'Ongoing' or r.get('classification') not in ('Class I', 'Class II', 'Not Yet Classified'):
            continue
        d = clean(r['product_description'])
        if WHOLESALE.search(d + ' ' + clean(r['reason_for_recall'])):
            continue
        groups.setdefault(r['event_id'], []).append((r, d))
    out = []
    for event, l in groups.items():
        names = []
        for r, d in l:
            n = re.sub(r'^(?:\(?[a-z0-9]{1,2}[.)]+\s*)+', '', d, flags=re.I)
            n = re.split(r'\bUPC\b|\bGTIN\b|\bNDC\b|\bNet\b|\bpackaged\b|\bingredients?\b|\bdistributed\b|\bmanufactured\b|\bkeep (?:refrigerated|frozen)\b|\bproduct of\b|;|\(|---|\bLabel', n, flags=re.I)[0]
            n = re.split(r',?\s*\d[\d./]*\s*-?(?:fl\.? ?)?(?:oz|ounce|lbs?|g|gm|kg|ml|ct|count|pack|bars?)\b', n, flags=re.I)[0].strip(' ,.:-/')
            if 4 < len(n) < 120 and re.search('[a-z]', n):
                names.append(re.sub(r"\b[A-Z][A-Z']{3,}\b", lambda m: m[0].capitalize(), n))
        if not names:
            continue
        r = l[0][0]
        codes = sorted({c for x, d in l for c in barcodes(d) + barcodes(clean(x.get('code_info')))})
        names = list(dict.fromkeys(names))
        d, why = r['report_date'], clean(r['reason_for_recall'])
        head, _, rest = why.partition(':')
        if kind == 'd' and len(head) < 70 and len(rest) > 15:  # the rule first, then what happened: say what happened
            why = rest.strip()
        out.append([kind, f'{d[:4]}-{d[4:6]}-{d[6:]}', cut('; '.join(names), 150), cut(why, 110),
                    'https://www.accessdata.fda.gov/scripts/ires/index.cfm?Event=' + str(int(event)), codes[:40], shops(r.get('distribution_pattern', ''))[:4], cut(r.get('code_info'), 90), ''])
    return out


def fda(kind, since, until):
    rows, q = [], urllib.parse.quote(f'report_date:[{since:%Y%m%d} TO {until:%Y%m%d}] AND status:Ongoing', safe=':')
    while len(rows) < 5000:
        j = json.loads(get(FDA % (kind, len(rows)) + q))
        rows += j['results']
        if len(rows) >= j['meta']['results']['total'] or not j['results']:
            break
    return rows


def main():
    a = argparse.ArgumentParser()
    for f in ('cpsc', 'food', 'drug'):
        a.add_argument('--' + f)
    a = a.parse_args()
    now = dt.date.today()
    since = now - dt.timedelta(365)
    load = lambda f, fetch: json.load(open(f)) if f else fetch()
    c = products(load(a.cpsc, lambda: json.loads(get(CPSC + since.isoformat()))))
    f = food(load(a.food, lambda: fda('food', since, now)), 'f')
    d = food(load(a.drug, lambda: fda('drug', since, now)), 'd')
    if len(c) < 150 or len(f) < 40:
        sys.exit(f'kept the old list: only {len(c)} product and {len(f)} food notices')
    rows = sorted(c + f + d, key=lambda r: r[1], reverse=True)
    if (now - dt.date.fromisoformat(rows[0][1])).days > 45:
        sys.exit('kept the old list: the newest notice is ' + rows[0][1])
    J = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    open(OUT, 'w').write('{"made":' + J(dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')) + ',"items":[\n' + ',\n'.join(map(J, rows)) + '\n]}\n')
    print(len(c), 'product,', len(f), 'food and', len(d), 'care notices,', sum(bool(r[5]) for r in rows), 'with barcodes,', os.path.getsize(OUT) // 1024, 'KB')


if __name__ == '__main__':
    main()
