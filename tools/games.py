#!/usr/bin/env python3
"""Rebuild d-games.json: full games that are free to keep right now, from GamerPower's public list.

Their terms allow any use when the page links back to GamerPower.com. Only whole games with an end date count, the ones
worth most first; keys, add-ons and betas are left out. The page hides a game once its offer is over.

  python3 tools/games.py
"""
import datetime as dt, json, os, re, sys, urllib.request

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'd-games.json')
SITE, STORES = 'https://www.gamerpower.com/', ['Epic Games Store', 'Steam', 'GOG', 'Itch.io', 'Prime Gaming', 'Android', 'iOS']
ADULT = r'hentai|sex|nude|nsfw|erotic|adult|gore|18\+'


def main():
    now = dt.datetime.now(dt.timezone.utc)
    ask = urllib.request.Request(SITE + 'api/giveaways?type=game', headers={'User-Agent': 'Mozilla/5.0 (compatible; feed reader)'})
    out = []
    for x in json.load(urllib.request.urlopen(ask, timeout=25)):
        title = re.sub(r'\s*(?:\([^)]*\))?\s*(?:Key )?Giveaway$', '', x['title']).strip()
        worth = re.fullmatch(r'\$(\d+\.\d\d)', x['worth'])
        store = next((s for s in STORES if s in x['platforms']), '')
        if x['status'] != 'Active' or x['end_date'] == 'N/A' or not worth or not store or re.search(r'\bkey\b|beta|early access', x['title'], re.I) or re.search(ADULT, x['title'] + x['description'], re.I):
            continue
        # they give the time without a zone, so a game leaves the page half a day early rather than late
        ends = dt.datetime.fromisoformat(x['end_date']).replace(tzinfo=dt.timezone.utc)
        if ends < now or not x['open_giveaway_url'].startswith(SITE) or not x['image'].startswith(SITE):
            continue
        phone = 'PC' not in x['platforms'] and ('Android' in x['platforms'] or 'iOS' in x['platforms'])
        out.append([title, round(float(worth[1]) * 100), store, 'phone' if phone else 'PC', f'{ends:%Y-%m-%dT%H:%MZ}', x['open_giveaway_url'][len(SITE):], x['image'][len(SITE):], x['published_date'][:10]])
    out = sorted(out, key=lambda x: -x[1])[:8]
    J = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    open(OUT, 'w').write('{"made":' + J(f'{now:%Y-%m-%dT%H:%MZ}') + ',"items":[\n' + ',\n'.join(map(J, out)) + '\n]}\n')
    print(len(out), 'free games')


if __name__ == '__main__':
    main()
