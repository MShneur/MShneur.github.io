#!/usr/bin/env python3
"""Rebuild d-top.json: every company offer on the site, rated against the others, best first.

Runs after tools/discounts.py and tools/games.py, and before tools/week.py, which takes its picks from here.
Each offer gets up to 100 points:

  worth    up to 50. What it saves a normal household, in dollars. Big sums count for more, but not in proportion:
           $15 gives 22 points, $40 gives 30, $200 gives 43 and $500 gives 50.
  easy     up to 30. Points come off for a credit check, a direct deposit, money you must spend, a plan that starts to
           cost money by itself, a fee, joining something, and offers only some people can get.
  fresh    up to 20. 10 if it is new here or its figure went up in the last 7 days, 6 if it ends in the next 14 days
           or is a weekday offer whose day is today,
           and 4 if the company's page was read today (2 if it was this week).

Whether a company pays this site is not known here, so it cannot count. Member finds, deals found by other sites and
discounts for one group of people are not rated.

The file also keeps the day each offer was first seen and its last figure. That is how "new" is known.

  python3 tools/rate.py [--show]    --show prints the points and writes nothing
"""
import datetime as dt, json, math, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
at = lambda *p: os.path.join(ROOT, *p)
OUT = at('d-top.json')
NOW = dt.datetime.now(dt.timezone.utc)
HERE = (NOW - dt.timedelta(hours=5)).date()  # the day in New York, near enough
GALLONS, FILLS, SPEND = 12, 30, 500          # a fill-up, fill-ups in a year, and dollars a month on one card
MONTHS = 'January February March April May June July August September October November December'.split()

# Where the page gives no sum. Used only to put offers in order, never shown.
GUESS = {'chase-q': 75, 'discover': 60, 'amex-blue': 90, 'double': SPEND * .02 * 12, 'circle': 60, 'dolly': 60, 'lowes-k': 40, 'outdoors': 80,
         'libby': 60, 'hoopla': 50, 'pluto': 30, 'credit': 30, 'freefile': 60, 'upside': 40, 'audible-d': 32, 'prime-t': 15, 'music-t': 39, 'prime-y': 45, 'prime-a': 7}
TODAY = 'today'
FOOD = {'beef-1', 'beef-4', 'beef-6', 'beef-0', 'uno', 'chuck-2', 'wendys-3', 'wendys-5'}  # the other weekday offers are a gas station, a store or a day out


def load(name):
    try:
        return json.load(open(at(name)))
    except Exception as e:
        print('without', name, type(e).__name__, e, file=sys.stderr)
        return {}


def dollars(s):
    m = re.search(r'\$([\d,]+(?:\.\d+)?)', s)
    return float(m[1].replace(',', '')) if m else 0


def ends(text):
    """The last day named in an offer's own words, as a date."""
    m = re.search(r'(?:until|by|before) (' + '|'.join(MONTHS) + r') (\d+)', text, re.I)
    if not m:
        return ''
    d = dt.date(HERE.year, MONTHS.index(m[1].title()) + 1, int(m[2]))
    return str(d if (HERE - d).days < 60 else d.replace(year=d.year + 1))


def offers():
    """(id, list it is in, kind, company, figure, dollars worth, is the sum exact, its words, last day, page read, first seen)"""
    dis = load('d-discounts.json')
    ok = lambda x: not x[-1] and (HERE - dt.date.fromisoformat(x[-2])).days < 90
    for id, name, k, cents, fills, what, how, _, seen, _ in filter(ok, dis.get('gas', [])):
        fee = re.search(r'\$([\d.]+) a month', what)
        worth = cents * (fills or FILLS) * GALLONS / 100 - (float(fee[1]) * 12 if fee else 0)
        yield id, 'gas', 'Gas', name, cents, worth, k == 'n', f'{what} {how}', '', seen, ''
    for id, name, k, fig, forw, what, rate, _, seen, _ in filter(ok, dis.get('cards', [])):
        yield id, 'cards', 'Cards', name, fig, dollars(fig) if k == 'b' else 0, k == 'b' and '$' in fig, f'credit check. {forw} {what}', ends(what) if k == 'b' else '', seen, ''
    for id, name, fig, forw, what, _, seen, _ in filter(ok, dis.get('banks', [])):
        yield id, 'banks', 'Banks', name, fig, dollars(fig), True, f'{forw} {what}', ends(what), seen, ''
    for id, name, k, fig, what, how, _, seen, _ in filter(ok, dis.get('free', [])):
        if id == 'chatgpt-business-t':
            continue  # account-specific; keep it on the Free trials shelf, not in ranked exports
        m, worth = re.match(r'(\d+) (month|day|week)s?', fig), 0
        if k == 't' and m:
            worth = dollars(what) / (12 if 'a year' in what else 1) * int(m[1]) / {'month': 1, 'day': 30, 'week': 4.3}[m[2]]
        yield id, 'free', {'t': 'Trials', 'd': 'Trials', 'k': 'Kids'}.get(k, 'Always free'), name, fig, worth, worth > 0, f'{"then it costs. " if k in "td" else ""}{what} {how}', ends(how), seen, ''
    for id, name, days, nth, fig, what, how, _, seen, _ in filter(ok, dis.get('days', [])):
        if not re.match(r'\d|Free|\$', fig):
            continue
        pct = re.match(r'(\d+)%', fig)
        worth = (int(pct[1]) * .25 if pct else 3 if 'with $5' in fig else 5) * (1 if nth else 4)   # a month of it, on a $25 bill
        if '¢' in fig:
            worth = int(re.match(r'\d+', fig)[0]) * GALLONS / 100
        yield id, 'days', 'Gas' if '¢' in fig else 'Food' if id in FOOD else 'Kids' if 'Kids' in name else 'Shopping' if id.startswith('walgreens') else 'Fun', name, fig, worth, False, f'{what} {how}', TODAY if str(HERE.isoweekday() % 7) in days and nth in ('', str((HERE.day + 6) // 7)) else '', seen, ''
    for id, name, k, fig, what, how, worth, *_, seen, _ in filter(ok, dis.get('join', [])):
        yield id, 'join', k, name, fig, worth, False, f'{what} {how}', ends(f'{what} {how}'), seen, ''
    for name, cents, store, on, last, url, _, *since in load('d-games.json').get('items', []):
        yield 'game-' + url.split('/')[-1], 'games', 'Games', name, 'Free', cents / 100, True, f'{store} account', last[:10], str(HERE), since[0] if since else ''


EASY = [(12, r'credit check'), (18, r'give blood'), (6, r'\$(?:[3-9]|\d\d),\d{3} in direct'), (14, r'direct deposit|paychecks|qualifying (?:activities|transactions)'), (5, r'some items only'), (8, r'then it costs|then \$[\d.]+ a month unless|until you stop it|\$\d+ a month\.'), (5, r'after you spend|debit purchases|paid up front'),
        (4, r'with an? \$\d+ purchase|with (?:a|your first) \$\d+ order|when you buy|when you spend|with a grown-up|with (?:any|a) purchase|grown-up order|a purchase of \$'), (4, r'monthly fee|for \$[\d.]+ a month'),
        (3, r'\b(?:join|sign up|register|app|members?|account|code)\b'), (8, r'ages 18 to 24|SNAP|fourth grade|ages 55|incomes? of|customers, in the'),
        (4, r'not in [A-Z]|local partner|takes part|one (?:Tuesday|Friday)|app shows which|check your own|card needed'), (3, r'new (?:checking |chase )?(?:customers|subscribers|lines)|have not had|first-time|never had')]


def points(worth, words, new, last, seen, now):
    """(worth, easy, fresh), each already in points"""
    a = min(50, 50 * math.log1p(max(worth, 0)) / math.log1p(500))
    words = re.sub(r'no (?:credit card|subscription)[^.]*\.', '', words, flags=re.I)
    b = max(0, 30 - sum(n for n, r in EASY if re.search(r, words, re.I)))
    age, left = (HERE - dt.date.fromisoformat(seen)).days, (dt.date.fromisoformat(last) - HERE).days if last else 99
    return a, b, (10 if new else 0) + (6 if now or 0 <= left <= 14 else 0) + (4 if age < 1 else 2 if age < 7 else 0)


def rate():
    old = load('d-top.json') if os.path.exists(OUT) else {}
    log, rows, first_run = old.get('log', {}), [], not old.get('log')
    for id, part, kind, name, fig, worth, exact, words, last, seen, since in offers():
        if last == TODAY:
            last, now = '', True
        else:
            now = False
        if last and last < str(HERE):
            continue
        # the day this offer, at this figure or better, first showed up. On the very first run nothing is called new unless its own source dates it
        begun, was = log.get(id, ['' if first_run else str(HERE), fig])
        if str(was) != str(fig):
            up = dollars(str(fig)) > dollars(str(was)) if '$' in str(fig) else float(re.sub(r'\D', '', str(fig)) or 0) > float(re.sub(r'\D', '', str(was)) or 0)
            begun = str(HERE) if up else begun
        begun = since or begun
        log[id] = [begun, fig]
        new = bool(begun) and (HERE - dt.date.fromisoformat(begun)).days < 7
        p = points(worth or GUESS.get(id, 0), words, new, last, seen, now)
        rows.append(dict(id=id, part=part, kind=kind, name=name, score=round(sum(p)), worth=round(worth) if exact else 0, new=begun if new else '', ends=last, free=str(fig).startswith('Free'), p=p))
    if len({r['id'] for r in rows}) < len(rows):
        raise ValueError('two offers share an id')
    rows.sort(key=lambda r: (-r['score'], r['name'], r['id']))
    n = 24
    soon = lambda r: r['ends'] and (dt.date.fromisoformat(r['ends']) - HERE).days <= 14
    lists = {'top': [r for r in rows if r['kind'] not in ('Always free', 'Games') and not (r['part'] == 'free' and r['kind'] == 'Kids')],
             'save': sorted([r for r in rows if r['worth'] >= 10 and r['kind'] != 'Games'], key=lambda r: (-r['worth'], -r['score'])),
             'free': [r for r in rows if r['part'] in ('free', 'games') and r['id'] != 'audible-d' or r['free']],
             'new': [r for r in rows if r['new'] or soon(r)]}
    return rows, {k: [r['id'] for r in (l if k == 'save' else mix(l))[:n]] for k, l in lists.items()}, log


def mix(rows):
    """Best first, but the same company or kind does not fill the top: of any six in a row, two of a kind at most, and one of a company."""
    out, left = [], rows[:]
    brand = lambda r: r['name'].split()[0]
    while left:
        near = out[-5:]
        r = next((r for r in left if sum(n['kind'] == r['kind'] for n in near) < 2 and brand(r) not in map(brand, near)), left[0])
        left.remove(r)
        out.append(r)
    return out


def main():
    rows, lists, log = rate()
    if '--show' in sys.argv:
        print(*(f'{k}: ' + ' '.join(l[:12]) for k, l in lists.items()), sep='\n')
        for i, r in enumerate(rows, 1):
            print(f"{i:3} {r['score']:3}  {r['p'][0]:4.0f} {r['p'][1]:3} {r['p'][2]:3}  {r['kind']:11} {r['name'][:34]:34} {r['id']:14} worth {r['worth'] or '-':>5} {'new ' + r['new'] if r['new'] else '':15} {'ends ' + r['ends'] if r['ends'] else ''}")
        return
    if len(rows) < 25:
        sys.exit(f'kept the old ratings: only {len(rows)} offers')
    here = {r['id'] for r in rows}
    J = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    text = '{"made":' + J(f'{NOW:%Y-%m-%dT%H:%MZ}') + ',"items":[\n' + ',\n'.join(J([r[k] for k in ('id', 'part', 'kind', 'score', 'worth', 'new', 'ends')]) for r in rows) + '\n],"show":' + J(lists) + ',"log":' + J({k: v for k, v in sorted(log.items()) if k in here or not k.startswith('game-')}) + '}\n'
    json.loads(text)
    open(OUT, 'w').write(text)
    print(len(rows), 'offers rated. Best:', ', '.join(f"{r['name']} {r['score']}" for r in rows[:6]))


if __name__ == '__main__':
    main()
