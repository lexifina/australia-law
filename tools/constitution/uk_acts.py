"""Adds the United Kingdom Acts named by the covering clauses of the Constitution to the australia-law repository as
reference texts, under foreign/united-kingdom/<year>-<name>/ (append-only: one new commit per Act on HEAD).

    python -X utf8 tools/constitution/uk_acts.py --src DIR            # write the files
    python -X utf8 tools/constitution/uk_acts.py --src DIR --commit   # ... and commit them on HEAD

Held: the Colonial Boundaries Act 1895 (58 & 59 Vict c 34), named by covering clause 8, as enacted on 6 July 1895
(the text the clause refers to). Not held: the Federal Council of Australasia Act 1885 (48 & 49 Vict c 60), which
covering clause 7 repeals: legislation.gov.uk carries it only as a scan of the printed statute book whose text
layer cannot be read.

1. Fetches into DIR (unless already there) the Act's enacted text as XML from legislation.gov.uk (SOURCE; sha256
   checked).
2. Writes intro.md (title, chapter, long title, date of Royal Assent, enacting words), one file per section
   (s-001.md ...), with subsections as "(1) ..." lines, and sch.md for the Schedule, in the repository's layout,
   plus README.md naming the Act, its source and the covering clause that names it.
3. Checks that the words written, headings and numbers aside, are every word of the XML's text nodes, in order.
4. --commit: one commit authored by the Parliament of the United Kingdom, dated 1970-01-01 noon UTC (the Act
   received Royal Assent on 1895-07-06, before 1970, and commenced that day; the true date is in the trailers);
   committer Lexifina, dated now, never earlier than HEAD's committer date. Kind: reference.
"""
import argparse
import datetime as dt
import hashlib
import os
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

NS = '{http://www.legislation.gov.uk/namespaces/legislation}'
ACT = {'url': 'https://www.legislation.gov.uk/ukpga/Vict/58-59/34/enacted/data.xml',
       'page': 'https://www.legislation.gov.uk/ukpga/Vict/58-59/34/enacted',
       'file': 'cba1895-enacted.xml', 'sha256': 'bcbbd4d3c083eb928a2902daaa05af2ed5d6d681ffa730784e6e905db46959dd',
       'folder': 'foreign/united-kingdom/1895-colonial-boundaries-act', 'assent': '1895-07-06',
       'citation': '58 & 59 Vict c 34', 'named_by': 'constitution/cc-8.md', 'clause': 'covering clause 8'}
WORD = re.compile(r'\w+')


def text(e) -> str:
    return ' '.join(''.join(e.itertext()).split())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True, type=Path)
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    f = a.src / ACT['file']
    if not f.exists():
        a.src.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(ACT['url'], headers={'User-Agent': 'Mozilla/5.0'})
        f.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    sha = hashlib.sha256(f.read_bytes()).hexdigest()
    if sha != ACT['sha256']:
        sys.exit(f'{f}: sha256 {sha} differs from {ACT["sha256"]}')
    root = ET.parse(f).getroot()
    prim = root.find(f'{NS}Primary')
    pre = prim.find(f'{NS}PrimaryPrelims')
    title = text(pre.find(f'{NS}Title'))
    files = {'intro.md': '\n'.join([f'# {title}', text(pre.find(f'{NS}Number')), text(pre.find(f'{NS}LongTitle')),
                                    text(pre.find(f'{NS}DateOfEnactment')),
                                    text(pre.find(f'{NS}PrimaryPreamble'))]) + '\n'}
    for g in prim.find(f'{NS}Body').findall(f'{NS}P1group'):
        head = text(g.find(f'{NS}Title'))
        p1 = g.find(f'{NS}P1')
        num = text(p1.find(f'{NS}Pnumber'))
        p2s = p1.findall(f'.//{NS}P2')
        lines = ([f'({text(p.find(f"{NS}Pnumber"))}) {text(p.find(f"{NS}P2para"))}' for p in p2s] if p2s
                 else [text(p1.find(f'{NS}P1para'))])
        files[f's-{int(num):03d}.md'] = f'# {num}. {head}\n' + '\n'.join(lines) + '\n'
    sch = prim.find(f'{NS}Schedules/{NS}Schedule')
    files['sch.md'] = (f'# {text(sch.find(f"{NS}Number"))}\n{text(sch.find(f"{NS}TitleBlock"))}\n'
                       + '\n'.join(text(i) for i in sch.iter(f'{NS}ListItem')) + '\n')
    want = WORD.findall(' '.join(text(t) for t in prim.iter(f'{NS}Text')))
    body = {'intro.md': 4, 'sch.md': 2}  # lines before the text: heading, number, title, date / heading, title
    got = [w for name, t in files.items() for w in WORD.findall('\n'.join(t.split('\n')[body.get(name, 1):]))]
    got = [w for w in got if not (w.isdigit() and len(w) == 1)]  # subsection numbers
    if got != want:
        sys.exit('the words written differ from the XML\'s text')
    files['README.md'] = (
        f'# {title}\n\n'
        f'{title} ({ACT["citation"]}), an Act of the Parliament of the United Kingdom, as enacted '
        f'({ACT["assent"]}).\n\n'
        f'- Reference text: not a law of the Commonwealth. {ACT["clause"].capitalize()} of the Commonwealth of '
        f'Australia Constitution Act ([`{ACT["named_by"]}`](../../../{ACT["named_by"]})) names it.\n'
        f'- Source: legislation.gov.uk, <{ACT["page"]}> (retrieved 2026-12-10); sha256 of the XML: `{sha}`.\n'
        '- Later status (legislation.gov.uk, revised text): s. 1(2), (3) and the Schedule repealed by the Statute '
        'Law (Repeals) Act 1989 (c. 43), s. 1(1), Sch. 1 Pt. VI.\n'
        '- Commit date 1970-01-01 (the Act is older); the true date is in the commit.\n'
        '- Reproduce: `python -X utf8 tools/constitution/uk_acts.py --src DIR --commit`.\n')
    d = Path(ACT['folder'])
    d.mkdir(parents=True, exist_ok=True)
    for name, t in files.items():
        (d / name).write_text(t, encoding='utf-8', newline='\n')
    print(f'{title}: {len(files) - 1} files; {len(got)}/{len(want)} words match')

    if a.commit:
        git = lambda *x, env=None: subprocess.run(['git', *x], check=True, capture_output=True,
                                                  env=env).stdout.decode('utf-8').strip()
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        when = max(now, dt.datetime.fromisoformat(git('log', '-1', '--format=%cI')) + dt.timedelta(seconds=1))
        env = dict(os.environ, GIT_AUTHOR_NAME='Parliament of the United Kingdom',
                   GIT_AUTHOR_EMAIL='ukpga-1895-34@legislation-gov-uk.invalid',
                   GIT_AUTHOR_DATE='1970-01-01T12:00:00+00:00', GIT_COMMITTER_DATE=when.isoformat())
        git('add', '--sparse', str(d), 'tools/constitution/uk_acts.py')
        msg = (f'{title}: reference text named by {ACT["clause"]} of the Constitution\n\n'
               f'The {title} ({ACT["citation"]}) as enacted, under {ACT["folder"]}/,\n'
               'from legislation.gov.uk. Royal Assent and commencement 6 July 1895; dated 1970-01-01 (before\n'
               '1970).\n\n'
               'tools/constitution/uk_acts.py recreates this commit.\n\n'
               f'Kind: reference\nIn-force: {ACT["assent"]}\nEnacted: {ACT["assent"]}\n'
               f'Named-by: {ACT["named_by"]}\nSource: {ACT["page"]}\nSource-sha256: {sha}\n')
        git('-c', 'user.name=Lexifina', '-c', 'user.email=australia-law@lexifina.com', 'commit', '-q', '-m', msg,
            env=env)
        print(git('log', '-1', '--format=%H'))


if __name__ == '__main__':
    main()
