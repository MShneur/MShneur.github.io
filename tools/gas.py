#!/usr/bin/env python3
"""Rebuild d-gas.json: what a gallon of gas costs this week, in the country and in five regions.

The US Energy Information Administration asks about a thousand stations every Monday and publishes the averages, which
belong to the public. The numbers are read from FRED, the free data service of the Federal Reserve Bank of St. Louis.
The old file stays if a number is missing, looks wrong or is more than 17 days old.

  python3 tools/gas.py
"""
import datetime as dt, json, os, sys, time, urllib.request

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'd-gas.json')
FRED = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id='
SERIES = [('the US', 'GASREGW'), ('the East Coast', 'GASREGECW'), ('the Midwest', 'GASREGMWW'), ('the Gulf Coast', 'GASREGGCW'),
          ('the Rocky Mountains', 'GASREGRMW'), ('the West Coast', 'GASREGWCW'), ('diesel', 'GASDESW')]
NOW = dt.datetime.now(dt.timezone.utc)


def read(code):
    """The newest week's price, the week before and a year before, in tenths of a cent."""
    for wait in (0, 3, 10):
        time.sleep(wait)
        try:
            s = urllib.request.urlopen(urllib.request.Request(FRED + code, headers={'User-Agent': 'Mozilla/5.0 (compatible; feed reader)'}), timeout=25).read().decode()
            break
        except Exception as e:
            print('again:', code, type(e).__name__, file=sys.stderr)
    else:
        raise ValueError(f'{code} did not open')
    rows = [(dt.date.fromisoformat(d), round(float(p) * 1000)) for d, p in (l.split(',') for l in s.split()[1:] if l.count(',') == 1) if p not in ('.', '')]
    (day, now), (_, before) = rows[-1], rows[-2]
    year = next(p for d, p in reversed(rows) if (day - d).days >= 364)
    if not all(1000 < p < 9000 for p in (now, before, year)) or (NOW.date() - day).days > 17 or abs(now / before - 1) > .3:
        raise ValueError(f'{code} looks wrong: {day} {now} {before} {year}')
    return str(day), [now, before, year]


def main():
    got = {name: read(code) for name, code in SERIES}
    week = got['the US'][0]
    if any(d != week for d, _ in got.values()):
        raise ValueError('the regions are from different weeks')
    text = json.dumps({'made': f'{NOW:%Y-%m-%dT%H:%MZ}', 'week': week, 'areas': [[n, *got[n][1]] for n, _ in SERIES]}, separators=(',', ':'))
    open(OUT, 'w').write(text + '\n')
    print(text)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        sys.exit(f'kept the old gas prices: {type(e).__name__} {e}')
