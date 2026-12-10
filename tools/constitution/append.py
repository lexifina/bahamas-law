"""Appends the Constitution of the Commonwealth of The Bahamas to the bahamas-law repository (append-only: new commits
on top of main, nothing rewritten).

    python -X utf8 tools/constitution/append.py --repo DIR [--src DIR] [--out DIR] [--commit] [--update-ref]

The Constitution is the Schedule to The Bahamas Independence Order 1973 (S.I. 1973 No. 1080). constitution/ already
holds the Order's own sections (s-001.md ... s-017.md, preamble.md); this tool adds the Schedule under
constitution/schedule/: preamble.md and one file per article (art-001.md ... art-137.md; lettered articles as
art-078-a.md, as the repo names lettered sections). Each file is "# <number>. <heading>" and then the article's
paragraphs, one per line, in the publisher's wording (quotes and dashes normalised as tools/pdftext.py does).

Sources (official, Bahamas Laws On-line, laws.bahamas.gov.bs), downloaded into --src (default: ./src) and checked
against the sha256 below:
1. the Constitution, revised edition LRO 1/2006, which notes "This is the text of the 1973 Constitution which to date
   has not been amended"; read from the PDF's own text layer with tools/pdftext.py (the repo's reader, PyMuPDF);
2. the Constitution (Amendment) Act, 2017 (No. 20 of 2017, assented 11 December 2017), a scan with no text layer:
   section 3 repeals Article 78 and replaces it with Articles 78, 78A and 78B, transcribed below (ACT_2017) from the
   scan, quotes and dashes normalised the same way;
3. the Constitution (Amendment) Act, 2017 (Appointed Day) Notice, 2018 (S.I. No. 18 of 2018): the Act came into
   operation on 10 May 2018.

Commits (made with git plumbing, so no working tree is needed; a blob-less clone is enough):
1. the Constitution as enacted, author S.I. 1973 No. 1080, dated noon America/Nassau on 1973-07-10;
2. Act No. 20 of 2017, author Act 20 of 2017, dated noon America/Nassau on 2018-05-10 (art-078.md replaced,
   art-078-a.md and art-078-b.md added);
3. constitution/schedule/README.md, a layout note added to constitution/README.md, and this tool (author Lexifina).
The committer is Lexifina <bahamas-law@lexifina.com>; committer dates are now (never before main's head). Without
--commit the files are only written to --out (default: ./out) for checking. --update-ref moves refs/heads/main to
the new head; pushing is left to the operator.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = 'https://laws.bahamas.gov.bs/cms/images/LEGISLATION/'
SOURCES = {
    'constitution': (BASE + 'PRINCIPAL/1973/1973-1080/1973-1080_1.pdf',
                     '91bfffec50a71b3d5d8cfa3a333528ba1d38b81fcf214a82aee65bd87bf33df0'),
    'act-2017-020': (BASE + 'AMENDING/2017/2017-0020A/2017-0020A.pdf',
                     'e082d4c80cb01b2ce0df5a50a1f0b3f59dcc347ef606510b1eb9d168e5444134'),
    'si-2018-018': (BASE + 'SUBORDINATE/2018/2018-0018/2018-0018_1.pdf',
                    '1d1f46bfdd560f248100128f799d1ebcc9085aef7f32942fea503a261a1cee43'),
}
DIR = 'constitution/schedule'
COMMITTER = ('Lexifina', 'bahamas-law@lexifina.com')

# Constitution (Amendment) Act, 2017, s. 3: "Article 78 of the Constitution is repealed and replaced as follows -".
ACT_2017 = {
    'art-078': """# 78. Functions of the Attorney-General
(1) The Attorney-General shall be the principal legal adviser to the Government of The Bahamas.
(2) The Attorney-General shall be responsible for the administration of legal affairs of The Bahamas and legal proceedings for and against the State shall be taken -
(a) in the case of civil proceedings, in the name of the Attorney-General;
(b) in the case of criminal proceedings, in the name of the Director of Public Prosecutions.
(3) The Attorney-General may, in any case involving considerations of public policy, national security or the international obligations of The Bahamas give general or specific directions to the Director of Public Prosecutions as to the exercise of the powers conferred upon the Director of Public Prosecutions by Article 78A(3) and the Director of Public Prosecutions shall act in accordance with those general or specific directions.
(4) Any specific directions given under paragraph (3) must be in writing, signed by the Attorney-General and published in the Gazette.
""",
    'art-078-a': """# 78A. Establishment of the office and functions of Director of Public Prosecutions
(1) There shall be a Director of Public Prosecutions of The Bahamas whose office shall be a public office.
(2) A person shall not be qualified to hold or act in the office of Director of Public Prosecutions unless he is qualified for appointment as a Justice of the Supreme Court.
(3) The Director of Public Prosecutions shall have power in any case in which he considers it desirable so to do -
(a) to institute and undertake criminal proceedings against any person before any court in respect of any offence against the law of The Bahamas;
(b) to take over and continue any such criminal proceedings that may have been instituted by any other person or authority; and
(c) to discontinue, at any stage before judgement is delivered, any such criminal proceedings instituted or undertaken by himself or any other person or authority.
(4) The powers of the Director of Public Prosecutions under paragraph (3) of this Article may be exercised by him in person or through any other person acting under and in accordance with his general or specific instructions.
(5) Where any other person or authority has instituted criminal proceedings, nothing in this paragraph shall prevent the withdrawal of those proceedings by or at the instance of the Director of Public Prosecutions.
(6) Subject to the provisions of Article 78 (3) and (4), in the exercise of the powers conferred upon the Director of Public Prosecutions by paragraph (3), the Director of Public Prosecutions shall not be subject to the direction or control of any other person or authority.
(7) For the purposes of this Article, any appeal from any determination in any criminal proceedings before any court, or any case stated or question of law reserved for the purposes of any such proceedings, to any other court in The Bahamas or to the Judicial Committee of Her Majesty's Privy Council or to such other court as may be prescribed by Parliament pursuant to this Constitution, shall be deemed to be part of those criminal proceedings:
Provided that the power conferred upon the Director of Public Prosecutions by paragraph (3)(c) shall not be exercised in relation to any appeal by a person convicted in any criminal proceedings or to any case stated or question of law reserved except at the instance of such person.
""",
    'art-078-b': """# 78B. Tenure of Director of Public Prosecutions
(1) The Director of Public Prosecutions -
(a) may hold office for a period of five years and shall, at the expiration of such period, be eligible for reappointment for a further period of five years, but may not hold the office beyond age sixty-eight, whichever is earlier; and
(b) shall not be eligible for re-appointment to office after having served a period of ten years in total.
(2) The Director of Public Prosecutions may be removed from office only for inability to discharge the functions of his office (whether arising from infirmity of body or mind or any other cause) or for misbehaviour and shall not be so removed except in accordance with the provisions of paragraph (5) of this Article.
(3) If the Prime Minister represents to the Governor-General that the question of removing the Director of Public Prosecutions from office for inability as aforesaid or for misbehaviour ought to be investigated, then -
(a) the Governor-General shall appoint a tribunal, which shall consist of a Chairman and not less than two other members, selected by the Governor-General, acting in accordance with the advice of the Judicial and Legal Service Commission, from among persons who hold or have held or are eligible to hold high judicial office; and
(b) the tribunal shall enquire into the matter and report on the facts thereof to the Governor-General and recommend to the Governor-General whether the Director of Public Prosecutions ought to be removed from office for inability as aforesaid or for misbehaviour.
(4) If the question of removing the Director of Public Prosecutions from office has been referred to a tribunal appointed under paragraph (3) of this Article, the Governor-General, acting in accordance with the advice of the Judicial and Legal Service Commission after such Commission has consulted with the Prime Minister, may suspend the Director of Public Prosecutions from performing the functions of his office and any such suspension may at any time be revoked by the Governor-General, acting in accordance with the advice of the Judicial and Legal Service Commission and shall in any case cease to have effect if the tribunal recommends to the Governor-General that the Director of Public Prosecutions should not be removed from office.
(5) Where the tribunal has recommended to the Governor-General that the Director of Public Prosecutions ought to be removed from office for inability as aforesaid or for misbehaviour, the Director of Public Prosecutions shall be removed from office by the Governor-General by instrument under the Public Seal.
(6) The Office of the Director of Public Prosecution shall not be abolished while there is a substantive holder thereof.
""",
}

MSG_1973 = """Constitution of the Commonwealth of The Bahamas as enacted (S.I. 1973 No. 1080, Schedule)

The Constitution of the Commonwealth of The Bahamas, set out in the Schedule to The Bahamas Independence Order 1973
(S.I. 1973 No. 1080): the text as enacted, in force from 1973-07-10, the day of independence. The preamble and 137
articles in 10 chapters, one file each under constitution/schedule/; the Order's own sections stay in constitution/.

Official text from Bahamas Laws On-line (Statute Law of The Bahamas), the revised edition LRO 1/2006, which notes:
"This is the text of the 1973 Constitution which to date has not been amended." Read from the PDF's text layer
(sha256 {sha}).

Law: S.I. 1973 No. 1080
Kind: constitution
In-force: 1973-07-10
Source: {url}
Act: The Constitution of the Commonwealth of The Bahamas
Provisions: 138
"""

MSG_2017 = """Constitution (Amendment) Act, 2017: Article 78 replaced by Articles 78, 78A and 78B

The Constitution (Amendment) Act, 2017 (No. 20 of 2017, assented 11 December 2017, Extraordinary Official Gazette of
11 December 2017), section 3, repeals Article 78 of the Constitution (Functions of Attorney-General) and replaces it
with Article 78 (Functions of the Attorney-General), Article 78A (Establishment of the office and functions of
Director of Public Prosecutions) and Article 78B (Tenure of Director of Public Prosecutions). In force 2018-05-10, the
day appointed by the Constitution (Amendment) Act, 2017 (Appointed Day) Notice, 2018 (S.I. No. 18 of 2018,
Extraordinary Official Gazette of 11 May 2018). Sections 4 (transitional provision) and 5 (repeal of The Bahamas
Constitution (Amendment) (No. 3) Act, 2002) do not alter the Constitution's text.

Official text from Bahamas Laws On-line: the Act as published in the Gazette, a scan without a text layer (sha256
{sha}); the three articles are transcribed from it.

Law: Act 20 of 2017
Kind: constitution
In-force: 2018-05-10
Source: {url}
Commencement: {si}
Affecting: Constitution art 78, art 78A, art 78B
"""

MSG_DOCS = """constitution/schedule/README.md and tools/constitution/append.py

The layout of constitution/ (the Order's sections, and the Constitution itself under schedule/), the sources with
their sha256, and the tool that recreates the Constitution's files and commits from the official texts.
"""


def fetch(key: str, src: Path) -> bytes:
    url, sha = SOURCES[key]
    path = src / url.rsplit('/', 1)[1]
    if not path.exists():
        src.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=120) as r:
            path.write_bytes(r.read())
    data = path.read_bytes()
    got = hashlib.sha256(data).hexdigest()
    if got != sha:
        raise SystemExit(f'{path.name}: sha256 {got}, expected {sha} (the publisher changed the file: check it)')
    return data


def schedule_1973(pdf: bytes) -> tuple[dict[str, str], list[tuple[str, list[str]]]]:
    """{file stem: text} for the preamble and the 137 articles, and the chapter/part headings printed before each."""
    sys.path.insert(0, str(HERE.parent))
    import pdftext as T
    popped: list[tuple[str, list[str]]] = []
    orig = T.strip_headings

    def strip(u):
        keep = list(u['paras'])
        orig(u)
        popped.append((u['label'], [' '.join(p['lines']) for p in keep[len(u['paras']):]]))
    T.strip_headings = strip
    try:
        out, _front = T.units(pdf, prefix='art', label='Art.', preamble=r'^WHEREAS')
    finally:
        T.strip_headings = orig
    vocab = T.vocabulary([p['lines'] for u in out.values() for p in u['paras']])
    files: dict[str, str] = {}
    for key, u in out.items():
        if u['kind'] == 'preamble':
            head = '# Preamble'
        else:
            num = u['label'].split()[-1]
            title = ' '.join(u['heading'] or []).rstrip('.')
            head = f'# {num}. {title}' if title else f'# {num}.'
        body = [T.join_lines(p['lines'], vocab) for p in u['paras'] if not p['heading']]
        files[key] = '\n'.join([head, *body]) + '\n'
    nums = [k for k in files if k.startswith('art-')]
    if len(nums) != 137 or 'preamble' not in files:
        raise SystemExit(f'expected the preamble and 137 articles, read {len(nums)}')
    # A heading popped from the unit before belongs to the unit after it.
    labels = ['Preamble'] + [f'Art. {int(k[4:7])}' for k in nums]
    heads = []
    for lab, h in popped:
        if h and lab in labels and labels.index(lab) + 1 < len(labels):
            heads.append((labels[labels.index(lab) + 1], h))
    return files, heads


def git(repo: Path, *args: str, inp: bytes | None = None, env: dict | None = None) -> str:
    r = subprocess.run(['git', *args], cwd=repo, input=inp, capture_output=True, check=True,
                       env={**os.environ, **(env or {})})
    return r.stdout.decode('utf-8').strip()


def put(repo: Path, tree: str, path: str, blob: str) -> str:
    """The tree with path set to blob, built level by level with mktree (only the trees on the path change)."""
    name, _, rest = path.partition('/')
    entries = {}
    if tree:
        for line in git(repo, 'ls-tree', tree).split('\n'):
            if line:
                meta, n = line.split('\t', 1)
                entries[n] = meta
    if rest:
        sub = entries.get(name, '').split()[-1] if name in entries else ''
        entries[name] = f'040000 tree {put(repo, sub, rest, blob)}'
    else:
        entries[name] = f'100644 blob {blob}'
    text = ''.join(f'{m}\t{n}\n' for n, m in entries.items())
    return git(repo, 'mktree', '--missing', inp=text.encode('utf-8'))


def commit(repo: Path, parent: str, files: dict[str, str], msg: str, author: tuple[str, str], adate: str,
           cdate: int) -> str:
    tree = git(repo, 'rev-parse', f'{parent}^{{tree}}')
    for path, text in sorted(files.items()):
        blob = git(repo, 'hash-object', '-w', '--stdin', inp=text.encode('utf-8'))
        tree = put(repo, tree, path, blob)
    env = {'GIT_AUTHOR_NAME': author[0], 'GIT_AUTHOR_EMAIL': author[1], 'GIT_AUTHOR_DATE': adate,
           'GIT_COMMITTER_NAME': COMMITTER[0], 'GIT_COMMITTER_EMAIL': COMMITTER[1],
           'GIT_COMMITTER_DATE': f'{cdate} +0000'}
    return git(repo, '-c', f'user.name={COMMITTER[0]}', '-c', f'user.email={COMMITTER[1]}',
               'commit-tree', tree, '-p', parent, inp=msg.encode('utf-8'), env=env)


def readme(heads: list[tuple[str, list[str]]], files: dict[str, str], retrieved: str) -> str:
    before = {lab: h for lab, h in heads}
    rows = []
    for stem, text in files.items():
        first = text.split('\n', 1)[0][2:]
        lab = 'Preamble' if stem == 'preamble' else f'Art. {int(stem[4:7])}'
        for h in (before.get(lab) or []) if not stem.startswith('art-078-') else []:
            rows.append(f'| **{h}** | |')
        rows.append(f'| {first} | [{stem}.md]({stem}.md) |')
    src = '\n'.join(f'- {u} (sha256 `{s}`)' for u, s in SOURCES.values())
    return f"""# The Constitution of the Commonwealth of The Bahamas

The Schedule to The Bahamas Independence Order 1973 (S.I. 1973 No. 1080), in force from 1973-07-10, as amended by the
Constitution (Amendment) Act, 2017 (No. 20 of 2017; in force 2018-05-10, S.I. No. 18 of 2018), which replaced Article
78 with Articles 78, 78A and 78B (the Director of Public Prosecutions). The publisher lists no other Act amending the
Constitution (its Acts by year, 1974 to 2026); the amendments put to the referendums of 2002 and 2016 were rejected.
The preamble and 139 articles (137 as enacted, 78A and 78B added), one file each.

Official texts from Bahamas Laws On-line (laws.bahamas.gov.bs), retrieved {retrieved}: the revised edition LRO 1/2006
of the Constitution (its text layer), the 2017 Act as gazetted (a scan; Articles 78, 78A and 78B transcribed) and the
Appointed Day Notice.

{src}

Recreated by [tools/constitution/append.py](../../tools/constitution/append.py). Chapter and Part headings are listed
below; they are not files.

| Provision | File |
| --- | --- |
""" + '\n'.join(rows) + '\n'


LAYOUT = """
## Layout

The files above are The Bahamas Independence Order 1973 itself (its preamble and sections 1 to 17). The Constitution
of the Commonwealth of The Bahamas is the Schedule to the Order: its preamble and articles are in
[schedule/](schedule/README.md), one file per article (`art-001.md` to `art-137.md`, with `art-078-a.md` and
`art-078-b.md`), as amended by the Constitution (Amendment) Act, 2017.
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--src', type=Path, default=Path('src'))
    ap.add_argument('--out', type=Path, default=Path('out'))
    ap.add_argument('--commit', action='store_true')
    ap.add_argument('--update-ref', action='store_true')
    ap.add_argument('--retrieved', default='2026-12-10', help='retrieval date named in the README')
    a = ap.parse_args()

    files, heads = schedule_1973(fetch('constitution', a.src))
    fetch('act-2017-020', a.src)
    fetch('si-2018-018', a.src)
    v1 = {f'{DIR}/{k}.md': v for k, v in files.items()}
    cur = dict(files)
    cur.update(ACT_2017)
    order = ['preamble'] + sorted(k for k in cur if k.startswith('art-'))
    cur = {k: cur[k] for k in order}
    v2 = {f'{DIR}/{k}.md': ACT_2017[k] for k in ACT_2017}
    doc_readme = readme(heads, cur, a.retrieved)

    for path, text in {**v1, **v2, f'{DIR}/README.md': doc_readme}.items():
        p = a.out / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8', newline='\n')
    print(f'{len(v1)} files as enacted, {len(v2)} by Act 20 of 2017, written to {a.out}')
    if not a.commit:
        return

    repo = a.repo
    head = git(repo, 'rev-parse', 'refs/heads/main')
    t = max(int(time.time()), int(git(repo, 'log', '-1', '--format=%ct', head)) + 1)
    rd = git(repo, 'show', f'{head}:constitution/README.md')
    if '## Layout' not in rd:
        rd = rd.rstrip('\n') + '\n' + LAYOUT
    c1 = commit(repo, head, v1, MSG_1973.format(sha=SOURCES['constitution'][1], url=SOURCES['constitution'][0]),
                ('S.I. 1973 No. 1080', 'si-1973-1080@laws-bahamas-gov-bs.invalid'), '1973-07-10T12:00:00-04:00', t)
    c2 = commit(repo, c1, v2, MSG_2017.format(sha=SOURCES['act-2017-020'][1], url=SOURCES['act-2017-020'][0],
                                              si=SOURCES['si-2018-018'][0]),
                ('Act 20 of 2017', 'act-2017-020@laws-bahamas-gov-bs.invalid'), '2018-05-10T12:00:00-04:00', t + 1)
    c3 = commit(repo, c2, {f'{DIR}/README.md': doc_readme, 'constitution/README.md': rd,
                           'tools/constitution/append.py': Path(__file__).read_text(encoding='utf-8')},
                MSG_DOCS, COMMITTER, f'{t + 2} +0000', t + 2)
    print('\n'.join([c1, c2, c3]))
    if a.update_ref:
        git(repo, 'update-ref', 'refs/heads/main', c3, head)


# ---------------------------------------------------------------------------------------------------------------
# Add the Bahamas Independence Act 1973 (UK, 1973 c. 27) as enacted, a reference text named by the Constitution.
#
#     python -X utf8 tools/constitution/append.py --independence-act [data.xml]
#
# Fetches (or reads) legislation.gov.uk's XML of the Act as enacted (SOURCE) and writes
# foreign/united-kingdom/1973-bahamas-independence-act/: one file per section (s-001 ... s-007) and per Schedule
# (schedule-1 ...), plus a README. The Bahamas Independence Order 1973 (S.I. 1973 No. 1080), whose Schedule is the
# Constitution, is made under this Act. Every <Text> element of the source must appear, in order, in the files
# written ("N/N"). Commit with Kind: reference, author the Parliament of the United Kingdom, author date noon
# (London) on the Royal Assent day, 1973-06-14. Standard library only.
# ---------------------------------------------------------------------------------------------------------------

import hashlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
import json
from pathlib import Path as _Path

UKPGA_SOURCE = 'https://www.legislation.gov.uk/ukpga/1973/27/enacted/data.xml'
OUT = _Path(__file__).resolve().parents[2] / 'foreign' / 'united-kingdom' / '1973-bahamas-independence-act'
NS = '{http://www.legislation.gov.uk/namespaces/legislation}'
LEVEL = {'P2': '({})', 'P3': '({})', 'P4': '({})', 'P5': '({})'}


def tag(e):
    return e.tag.replace(NS, '')


def text_of(e):
    return re.sub(r'\s+', ' ', ''.join(e.itertext())).strip()


def emit(e, out, prefix=''):
    t = tag(e)
    if t == 'Text':
        out.append(prefix + text_of(e))
        return ''
    if t in ('Title', 'Number', 'Reference') or t == 'Pnumber':
        return prefix
    if t in LEVEL:
        num = e.find(NS + 'Pnumber')
        prefix = prefix + LEVEL[t].format(num.text.strip()) + ' ' if num is not None else prefix
    if t == 'Tabular':
        for row in e.iter():
            if row.tag.endswith('}tr'):
                out.append('| ' + ' | '.join(text_of(c) for c in row if c.tag.endswith(('}td', '}th'))) + ' |')
        return ''
    for c in e:
        prefix = emit(c, out, prefix) or ''
    return prefix


def independence_act():
    xml = [a for a in sys.argv if a.endswith('.xml')]
    raw = _Path(xml[0]).read_bytes() if xml else urllib.request.urlopen(
        urllib.request.Request(UKPGA_SOURCE, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read()
    root = ET.fromstring(raw)
    files = {}
    pre = root.find('.//' + NS + 'PrimaryPrelims')
    lt = pre.find(NS + 'LongTitle')
    ef = pre.find('.//' + NS + 'EnactingText')
    files['preamble'] = '# Long title and enacting formula\n\n%s\n\n%s\n' % (text_of(lt), text_of(ef))
    body = root.find('.//' + NS + 'Body')
    for g in body.iter(NS + 'P1group'):
        p1 = g.find(NS + 'P1')
        n = p1.find(NS + 'Pnumber').text.strip()
        out = []
        emit(p1, out)
        files['s-%03d' % int(n)] = '# %s. %s\n\n%s\n' % (n, text_of(g.find(NS + 'Title')), '\n\n'.join(out))
    for s in root.iter(NS + 'Schedule'):
        num = text_of(s.find(NS + 'Number'))
        title = text_of(s.find('.//' + NS + 'TitleBlock'))
        out = []
        sb = s.find(NS + 'ScheduleBody')
        for c in sb:
            if tag(c) == 'P1':
                n = c.find(NS + 'Pnumber').text.strip()
                sub = []
                emit(c, sub)
                out.append(n + '. ' + '\n\n'.join(sub))
            elif tag(c) in ('Pblock', 'Part'):
                for x in c:
                    if tag(x) == 'Title':
                        out.append('## ' + text_of(x))
                    elif tag(x) == 'P1':
                        n = x.find(NS + 'Pnumber').text.strip()
                        sub = []
                        emit(x, sub)
                        out.append(n + '. ' + '\n\n'.join(sub))
                    else:
                        emit(x, out)
            else:
                emit(c, out)
        files['schedule-%s' % num.split()[-1]] = '# %s: %s\n\n%s\n' % (num, title, '\n\n'.join(out))
    texts = [text_of(t) for t in root.find('.//' + NS + 'Primary').iter(NS + 'Text')]
    texts = [t for t in texts if t]
    joined = '\n'.join(files[k] for k in sorted(files, key=lambda k: (k != 'preamble', k.startswith('sch'), k)))
    pos = ok = 0
    for t in texts:
        i = joined.find(t, pos)
        if i >= 0:
            ok += 1
            pos = i + len(t)
    print("%d/%d source text elements in order" % (ok, len(texts)))
    if "--debug" in sys.argv: [print(repr(t[:150])) for t in texts if t not in joined]
    if ok != len(texts):
        sys.exit(1)
    OUT.mkdir(parents=True, exist_ok=True)
    files['README'] = README.format(n=sum(k.startswith('s-') for k in files), m=sum(k.startswith('sch') for k in files),
                                    url=UKPGA_SOURCE, sha=hashlib.sha256(raw).hexdigest())
    for k, v in files.items():
        (OUT / (k + '.md')).write_text(v, encoding='utf-8', newline='\n')
    print(sorted(files))


README = """# Bahamas Independence Act 1973 (United Kingdom, 1973 c. 27)

Reference text named by the Constitution: The Bahamas Independence Order 1973 (S.I. 1973 No. 1080), whose Schedule
is the Constitution of the Commonwealth of The Bahamas, was made under this Act; s. 1 fixes the appointed day,
10 July 1973. It is an Act of the Parliament of the United Kingdom, not Bahamian legislation.

- Royal Assent 1973-06-14.
- Text: the Act as enacted, from legislation.gov.uk ({url}), Crown copyright, Open Government Licence v3.0.
  Spelling errors of the source are kept (s. 1(2) "1he Bahamas").
- The long title and enacting formula (preamble.md), one file per section ({n}) and per Schedule ({m}). Marginal citations are left out.
- Source XML sha256: {sha}
"""


# ---------------------------------------------------------------------------------------------------------------
# constitution/schedule/notes.json: the editorial notes of the revised edition LRO 1/2006 and the 2017 amendment
#
#     python -X utf8 tools/constitution/append.py --notes <lro-1-2006.txt>
#
# <lro-1-2006.txt> is the text layer of the LRO 1/2006 PDF (SOURCES' first entry). Its five footnotes are quoted
# against the provisions their markers follow; each footnote must occur in the text ("N/N"). Commit with
# Kind: documentation.
# ---------------------------------------------------------------------------------------------------------------
LRO_URL = 'https://laws.bahamas.gov.bs/cms/images/LEGISLATION/PRINCIPAL/1973/1973-1080/1973-1080_1.pdf'
ACT_2017_URL = 'https://laws.bahamas.gov.bs/cms/images/LEGISLATION/AMENDING/2017/2017-0020A/2017-0020A.pdf'
LRO_NOTES = [
    ('Title (S.I. 1973 No. 1080)', 'This is the text of the 1973 Constitution which to date has not been amended.'),
    ('Article 5(2) ("the Immigration Act 1967")', 'Statute Law of the Bahama Islands, No. 25 of 1967.'),
    ('Article 96(7) ("the Commissions of Inquiry Act")', 'Statute Law of The Bahamas, 2000 Revised Edition, Ch. 184.'),
    ('Article 102(7) ("the Commissions of Inquiry Act")', 'Statute Law of The Bahamas, Revised Edition 2000, Ch. 184.'),
    ('Article 137(1), "the Police Force" ("the Police Act 1965")',
     'Statute Law of The Bahamas, 2000 Revised Edition, Ch. 205.'),
]
NOTES_LINE = ('Editorial notes of the revised edition LRO 1/2006 (footnotes) and the 2017 amendment: '
              '[notes.json](notes.json).')


def lro_notes(txt_path):
    text = re.sub(r'\s+', ' ', _Path(txt_path).read_text(encoding='utf-8'))
    ok = sum(1 for _, n in LRO_NOTES if n in text)
    print('%d/%d notes found in the LRO text' % (ok, len(LRO_NOTES)))
    if ok != len(LRO_NOTES):
        sys.exit(1)
    data = {'status': [], 'notes': [{'provision': p, 'note': n + ' (LRO 1/2006 footnote)', 'source': LRO_URL}
                                    for p, n in LRO_NOTES]}
    data['notes'].append({'provision': 'Articles 78, 78A, 78B',
                          'note': 'Article 78 repealed and replaced by Articles 78, 78A and 78B by the Constitution '
                                  '(Amendment) Act, 2017 (No. 20 of 2017), s. 3; in operation 2018-05-10 (S.I. No. 18 '
                                  'of 2018). The LRO 1/2006 note on the title predates it.',
                          'source': ACT_2017_URL})
    base = _Path(__file__).resolve().parents[2] / 'constitution' / 'schedule'
    (base / 'notes.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8',
                                     newline='\n')
    readme = base / 'README.md'
    body = readme.read_text(encoding='utf-8')
    if NOTES_LINE not in body:
        readme.write_text(body.rstrip('\n') + '\n\n' + NOTES_LINE + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    if '--independence-act' in sys.argv:
        independence_act()
    elif '--notes' in sys.argv:
        lro_notes(sys.argv[sys.argv.index('--notes') + 1])
    else:
        main()
