# The observations of interactiondesign.nl, written from his published lines (his 2026-12-15:
# "There needs to be 20 visible but there can be unlimited input. so the visible is randomised every time.").
#
# The collection lives on his disk (capture-inbox/ONELINERS/published-lines.json); src/observations.json is its
# public part (the current wording of each line and its move), and the page, index.md and llms.txt are written from it.
#
#   python3 src/observations.py merge <workbench dump> <collection>   a line he published on the workbench goes in;
#                                                                     a new wording replaces the old, the old goes to history
#   python3 src/observations.py build [<collection>]                  (with a collection: refresh src/observations.json first)
#
# His headline, text and source go out word for word. The page's design stays as it is; only the list, the first
# slide (for readers without script) and the counter are written here.
import json, re, sys, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBS = os.path.join(ROOT, 'src', 'observations.json')
SHOW = 20
WORDS = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen '
         'seventeen eighteen nineteen').split()
TENS = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()


def words(n):
    if n < 20: return WORDS[n]
    if n < 100: return TENS[n // 10 - 2] + ('-' + WORDS[n % 10] if n % 10 else '')
    return str(n)


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def read(p):
    return open(p, encoding='utf-8').read()


def write(p, s):
    open(p, 'w', encoding='utf-8').write(s)


def merge(dump, collection):
    C = json.load(open(collection, encoding='utf-8'))
    by = {l['key']: l for l in C['lines']}
    news, changed, missing = [], [], []
    for row in read(dump).splitlines():
        if '{' not in row: continue
        d = json.loads(row[row.index('{'):])
        x = d.get('data') or {}
        if x.get('state') != 'published': continue
        key = 'workbench:' + d['id']
        now = {k: x.get(k) or '' for k in ('h1', 'h2', 'sub', 'source')}
        if d['id'] not in C['moves']: missing.append(d['id'])
        if key not in by:
            line = {'key': key, 'pattern': d['id'], **now, 'published_at': x.get('publishedAt'),
                    'from': 'one-liners workbench (e9eb5b97), his Publish', 'history': []}
            C['lines'].append(line); by[key] = line; news.append(key)
        else:
            line = by[key]
            if any(line[k] != now[k] for k in now) and (x.get('publishedAt') or '') > (line.get('published_at') or ''):
                line['history'].append({k: line[k] for k in ('h1', 'h2', 'sub', 'source', 'published_at')})
                line.update(now); line['published_at'] = x.get('publishedAt'); changed.append(key)
    if news or changed:
        C['updated_at'] = datetime.date.today().isoformat()
        write(collection, json.dumps(C, ensure_ascii=False, indent=1) + '\n')
    print('new:', news or 'none'); print('new wording:', changed or 'none')
    if missing: print('NEEDS A MOVE (write it from the pattern brief, show it to him beside the line):', sorted(set(missing)))
    return not missing


def public(collection):
    C = json.load(open(collection, encoding='utf-8'))
    out = []
    for l in C['lines']:
        if l['pattern'] not in C['moves']: sys.exit(f"no move for {l['pattern']} ({l['key']}); write it first")
        out.append({'h1': l['h1'], 'h2': l['h2'], 'sub': l['sub'], 'source': l['source'], 'move': C['moves'][l['pattern']]['move']})
    write(OBS, json.dumps(out, ensure_ascii=False, indent=2) + '\n')


def build():
    S = json.load(open(OBS, encoding='utf-8'))
    n, show = len(S), min(SHOW, len(S))
    f = S[0]
    # index.html: the list, the first slide for readers without script, the counter
    p = os.path.join(ROOT, 'index.html'); h = read(p)
    h = re.sub(r'const slides = \[.*?\n\];', lambda m: 'const slides = ' + json.dumps(S, ensure_ascii=False, indent=2) + ';', h, count=1, flags=re.S)
    turn = f' <span class="turn">{esc(f["h2"])}</span>' if f['h2'] else ''
    h = re.sub(r'<span class="label k" id="move">.*?</span>', f'<span class="label k" id="move">↳ {esc(f["move"])}</span>', h, count=1)
    h = re.sub(r'<h2 id="headline">.*?</h2>', f'<h2 id="headline">{esc(f["h1"])}{turn}</h2>', h, count=1)
    h = re.sub(r'<p id="sub">.*?</p>', f'<p id="sub">{esc(f["sub"])}</p>', h, count=1)
    h = re.sub(r'<span class="label" id="source">.*?</span>', f'<span class="label" id="source">Source: {esc(f["source"])}</span>', h, count=1)
    h = re.sub(r'<span class="label" id="count">.*?</span>', f'<span class="label" id="count">1 / {show}</span>', h, count=1)
    write(p, h)
    # index.md: every observation, the same words a person can reach on the page
    p = os.path.join(ROOT, 'index.md'); m = read(p)
    body = (f"Every visit shows {words(show)} of these {words(n)}, picked at random, with arrows through them; a reload picks again.\n\n"
            + '\n'.join(f"### {k}. {s['h1']}{' ' + s['h2'] if s['h2'] else ''}\n\n{s['sub']}\n\nSource: {s['source']}. Move: {s['move']}\n"
                        for k, s in enumerate(S, 1)))
    m = re.sub(r'(## Observations\n\n).*?(\n## )', lambda x: x.group(1) + body + x.group(2), m, count=1, flags=re.S)
    write(p, m)
    # llms.txt: the count
    p = os.path.join(ROOT, 'llms.txt')
    write(p, re.sub(r'(index\.md\): )[\w-]+( cases where)', lambda x: x.group(1) + words(n) + x.group(2), read(p), count=1))
    print(f'built: {n} observations, {show} shown per visit')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['merge'] and len(a) == 3: sys.exit(0 if merge(a[1], a[2]) else 2)
    elif a[:1] == ['build']:
        if len(a) == 2: public(a[1])
        build()
    else: sys.exit(__doc__ or 'usage: merge <dump> <collection> | build [<collection>]')
