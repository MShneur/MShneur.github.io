"""The brands that approved us in the partner network, read from our own database.

approved() gives {store slug: (name, website host, partner link, pages it lets us link to)}, or {} when the list cannot be read, so every caller
works the same with or without it. paid(url) turns a company's page into our partner link when that company approved us.
Being approved is not a deal: this list only changes where a link goes and which stores we ask for products.

  python3 tools/partners.py      say how many brands are approved, and which links on the site now go through them
"""
import functools, json, os, re, sys, urllib.parse, urllib.request

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
LIST = 'https://thtliteakxkqkcejncpm.supabase.co/rest/v1/rpc/impact_approved_brands_v1'
LINK = re.compile(r'https://[a-z0-9-]+(?:\.[a-z0-9-]+)+/c/\d+/\d+/\d+/?')  # a plain partner link: our account, the ad, the brand


def host(url):
    return re.sub(r'^www\d?\.', '', (urllib.parse.urlsplit(url if '//' in url else 'https://' + url).hostname or '').lower())


def brands(rows):
    """Only complete rows with a link we recognize. Anything else is left out."""
    out = {}
    for x in rows:
        link = str(x.get('link') or '').split('?')[0]
        # "X Walmart Seller" is one seller's program. It must never turn every Walmart link into theirs.
        if LINK.fullmatch(link) and x.get('slug') and not re.search(r'\bseller\b', x.get('name') or '', re.I):
            out[x['slug']] = (x.get('name') or x['slug'], host(x.get('site') or ''), link, [d.split('//')[-1].split('/')[0] for d in x.get('deep') or []])
    return out


@functools.cache
def _read():
    """The approved brands, or None when the list could not be read. An empty list is a real answer: nobody is approved."""
    try:
        key = re.search(r'sb_publishable_[\w-]+', open(os.path.join(HERE, 'auth.js')).read())[0]  # the public key every visitor's page uses
        r = urllib.request.Request(LIST, b'{}', {'apikey': key, 'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0 (compatible; feed reader)'})
        return brands(json.load(urllib.request.urlopen(r, timeout=20)))
    except Exception as e:
        print('no list of approved brands today:', type(e).__name__, str(e)[:60], file=sys.stderr)
        return None


def approved():
    return _read() or {}


def known():
    """True when the list was read, even if it is empty."""
    return _read() is not None


def covers(deep, at):
    return any(at == host(d.removeprefix('*.')) or d.startswith('*.') and at.endswith(d[1:]) for d in deep)


def link_for(at):
    """The one partner link whose own program takes links to pages on this website. When two programs claim it, neither is used."""
    found = {link for _, site, link, deep in approved().values() if site == at and covers(deep, at)}
    return found.pop() if len(found) == 1 else None


def for_page():
    """[website, partner link] for every brand whose own website takes links to single pages. The page turns every link to one of
    these sites into our partner link and marks it, whichever list the link came from."""
    return sorted([site, link_for(site)] for site in {site for _, site, _, _ in approved().values() if site} if link_for(site))


def paid(url):
    """Our partner link to this same page, when the brand allows links to single pages of that website. Otherwise the page itself."""
    link = link_for(host(url))
    return f'{link}?u={urllib.parse.quote(url, safe="")}' if link else url


if __name__ == '__main__':
    a = approved()
    print(len(a), 'approved brands:', ', '.join(sorted(b[0] for b in a.values())) or 'none read')
    urls = sorted({u for u in re.findall(r'https://[^"]+', open(os.path.join(HERE, 'd-discounts.json')).read())})
    print('offers on the site that go through them:', ', '.join(host(u) for u in urls if paid(u) != u) or 'none')
