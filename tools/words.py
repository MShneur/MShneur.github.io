#!/usr/bin/env python3
"""Sorts products from any store into one set of departments, by what they are called.

text/about.txt holds a block for every kind of product. Its "google" line has the number of that kind in Google's public
product categories, then our department and type. Stores and partner feeds that send Google's category use it (`of_google`);
everything else is sorted by its title (`place`). The page (index.html, `sort0` and `placeOf`) does the same; keep them alike.
  python3 tools/words.py            products on the clearance list that have no block yet, most common first
  python3 tools/words.py --all      one line for every product: department, type, block and title
"""
import collections, json, re, sys, urllib.request

LIST = 'https://penny.mstep.org/data/hd-clearance.json'


def words(s):
    return [w for w in (w.strip('.-/') for w in re.findall(r"[a-z0-9][a-z0-9'+/.-]*", re.sub('[™®©"“”]', '', s.lower()))) if w]


def one(w):
    """screws -> screw, boxes -> box, hoses -> hose, glass -> glass"""
    if len(w) < 4:
        return w
    return w[:-2] if re.search(r'(ch|sh|ss|x)es$', w) else w[:-1] if re.search(r'[a-rt-z]s$', w) and not w.endswith('us') else w


def load(path='text/about.txt'):
    """blocks: kind -> its three texts; names: name -> kind; skip: words that name nothing; at: kind -> [google, department, type];
    branch: Google number -> department, with the departments in the order they are shown"""
    blocks, names, skip, at, branch = {}, {}, set(), {}, {}
    for b in open(path, encoding='utf-8').read().split('\n\n'):
        l = [x for x in b.split('\n') if x and x[0] != '#']
        if l and l[0].startswith('skip '):
            skip = set(l[0].split()[1:])
        elif len(l) == 3 and l[0].startswith('dept '):
            for n in l[2].split()[1:]:
                branch[n] = l[0][5:]
        elif len(l) == 3:
            all_ = l[0].split(', ')
            blocks[all_[0]] = l[1].split(' | ')
            at[all_[0]] = l[2].removeprefix('google ').split(' | ')
            for n in all_:
                names.setdefault(' '.join(map(one, words(n))), all_[0])
    return blocks, names, skip, at, branch


CUT = re.compile(r"\([^)]*\)?|&nbsp;|(?: x )?(?:cut to|custom|random|varying) length|all[- ]in[- ]one|[™®©]", re.I)
MAIN = re.compile(r" with | without | [wW]/| for | in | featuring | fits | to add | powered by | works with | compatible | replaces ")
PIECE = re.compile(r",\s|; | - | x (?=[A-Z][a-z])")
MIDDLE = set('sch schedule dwv hub no-hub spg spigot fpt mpt fip mip fnpt npt nominal dia degree type s h oc slip male female'.split())


FITTING = [('pvc fitting', r'\b(?:c?pvc|abs|dwv)\b'), ('pex fitting', r'\bpex\b'), ('copper fitting', r'\bcopper\b'),
           ('pipe fitting', r'\b(?:galvanized|malleable|black|brass|bronze|stainless)\b')]


def sort0(name, names, skip):
    """The block a title belongs to. For a pipe fitting its material decides."""
    k = find(name, names, skip)
    return next((f for f, m in FITTING if re.search(m, name, re.I)), k) if k in dict(FITTING) else k


def find(name, names, skip):
    """The block a title belongs to. What stands before "with", "for" or "in" is the product. Of its pieces the first one
    counts most, then the last. In a piece, a name at the end beats a name anywhere else in it."""
    name = re.sub(r"([a-z]{4})\d\b", r"\1 ", re.sub(r"(\d) in\.?(?= )", r"\1in.", CUT.sub(' ', name)))
    plain = lambda w: w in skip or re.search(r'\d', w) or len(w) < 3
    parts = next((l for l in ([w for w in map(words, PIECE.split(m)) if not all(map(plain, w))] for m in MAIN.split(name)) if l), [])
    for part in parts[:1] + parts[:0:-1] + [words(name.replace('-', ' '))]:  # and at last the whole title
        k = list(map(one, part)); e = len(k)
        while e:
            for n in range(min(6, e), 0, -1):
                hit = names.get(' '.join(k[e - n:e]))
                if hit:
                    return hit
            if not plain(part[e - 1]):
                break
            e -= 1
        for l in (k, [one(w) for w in part if not re.search(r'\d', w) and w not in MIDDLE]):  # then without numbers and pipe sizes
            for n in range(min(6, len(l)), 1, -1):
                for a in range(len(l) - n, -1, -1):
                    hit = names.get(' '.join(l[a:a + n]))
                    if hit:
                        return hit
    return ''


HOLIDAY = re.compile(r'\b(?:christmas|xmas|holiday|halloween|santa(?! (?:maria|loma|fe|cruz|rosa|monica|barbara))|nutcracker|thanksgiving|easter|hanukkah|menorah|snowman|reindeer)\b', re.I)

OUTSIDE = re.compile(r'\b(?:outdoor|patio)\b', re.I)


def place(name, names, skip, at):
    """(department, type) of a title. One that nothing matches goes to More."""
    g = at.get(sort0(name, names, skip))
    if HOLIDAY.search(name) and (not g or g[1] != 'Holiday'):
        return 'Holiday', 'Lights' if g and g[1] == 'Lighting and fans' else 'Decorations'
    if g and g[2] == 'Furniture' and OUTSIDE.search(name):
        return 'Patio and grills', 'Patio furniture'
    return (g[1], g[2]) if g else ('More', '')


TREE = 'https://www.google.com/basepages/producttype/taxonomy-with-ids.en-US.txt'


def tree(text):
    """Google's list, as number -> [number, its parent's number, ...] and path -> number"""
    of = {p: n for n, p in (l.split(' - ', 1) for l in text.splitlines() if l and l[0] != '#')}
    up = {}
    for p, n in of.items():
        q = p.split(' > ')
        up[n] = [of[' > '.join(q[:i])] for i in range(len(q), 0, -1)]
    return up, of


ADULT = '772'


def of_google(category, at, branch, up, of):
    """(department, type) for a category out of a partner's feed: its number, or its path in words. None if unknown or for adults."""
    n = str(category).strip()
    n = n if n in up else of.get(re.sub(r'\s*>\s*', ' > ', n))
    if not n or ADULT in up[n]:
        return None
    for x in up[n]:  # the category itself, then the wider ones above it
        if x in branch:
            return branch[x], ''
        for g in at.values():
            if g[0] == x:
                return g[1], g[2]
    return 'More', ''


if __name__ == '__main__':
    _, names, skip, at, _ = load()
    j = json.loads(urllib.request.urlopen(LIST, timeout=60).read()) if len(sys.argv) < 2 or sys.argv[-1].startswith('--') else json.load(open(sys.argv[-1]))
    col = {f: i for i, f in enumerate(j['fields'])}
    l = [(sort0(v[col['name']], names, skip), v[col['name']]) for v in j['items'] if float(v[col['lowest_c']] or 0) > 1]
    if '--all' in sys.argv:
        for k, n in l:
            print(' | '.join((*place(n, names, skip, at), k, n)))
        sys.exit()
    miss = collections.Counter(' '.join([w for w in words(re.split(r',\s| - | with | for | \(', n)[0]) if w not in skip and not re.search(r'\d', w)][-2:]) for k, n in l if not k)
    print(f'{len(l)} products, {sum(1 for k, _ in l if k) * 100 // max(1, len(l))}% have a text. The most common without one:')
    for w, n in miss.most_common(40):
        print(f'{n:4} {w}')
