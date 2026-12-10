"""Writes constitution/notes.json from the endnotes of the Federal Register of Legislation's latest compilation of
the Commonwealth of Australia Constitution Act, adds the line about it to constitution/README.md, and with --commit
commits them on HEAD (append-only, one commit, Kind: documentation).

    python -X utf8 tools/constitution/notes.py --src DIR [--commit]

1. Fetches into DIR (unless already there) the Word document of the latest compilation (C2013Q00005, compilation 6,
   in force from 29 July 1977, rectified version 1) from the Register's API (SOURCE; sha256 checked).
2. Reads the two endnote tables: Endnote 3 (legislation history: each Act, its number and year, assent,
   commencement, application/saving/transitional provisions) and Endnote 4 (amendment history: each provision and
   how it was affected, in the Register's abbreviations from Endnote 2: ad = added, am = amended, rep = repealed,
   rs = repealed and substituted).
3. notes.json: "notes" holds every row of both tables, worded as the Register prints them; "status" lists the
   provisions the amendment history shows as repealed, with the repealing Act and its commencement date from the
   legislation history.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

DOC = ("https://api.prod.legislation.gov.au/v1/documents(titleid='C2004Q00685',start=1977-07-29,"
       "retrospectivestart=1977-07-29,rectificationversionnumber=1,type='Primary',uniqueTypeNumber=0,volumeNumber=0,"
       "format='Word')")
SHA256 = 'be3d450c8644f203b9c22c50772d87a57cc715a42e53f731b37e8610987abd32'
SOURCE = 'https://www.legislation.gov.au/C2004Q00685/latest/text'
MONTHS = {m: i for i, m in enumerate(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'June', 'July', 'Aug', 'Sept', 'Oct', 'Nov',
                                      'Dec'], 1)}
LINE = ('- `notes.json`: the Register\'s endnotes for the latest compilation (legislation history and amendment '
        'history, as printed) and the repealed provisions; made by `tools/constitution/notes.py`.\n')


def cell_text(c: str) -> str:
    paras = re.findall(r'<w:p[ >].*?</w:p>', c, re.S)
    return ' '.join(' '.join(''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', p)).split()) for p in paras).strip()


def tables(xml: str) -> list:
    out = []
    for t in re.findall(r'<w:tbl>.*?</w:tbl>', xml, re.S):
        rows = [[cell_text(c) for c in re.findall(r'<w:tc>.*?</w:tc>', r, re.S)]
                for r in re.findall(r'<w:tr[ >].*?</w:tr>', t, re.S)]
        out.append(rows)
    return out


def day(s: str) -> str:
    d, m, y = s.split()
    return dt.date(int(y), MONTHS[m], int(d)).isoformat()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True, type=Path)
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    f = a.src / 'C2013Q00005-r1.docx'
    if not f.exists():
        a.src.mkdir(parents=True, exist_ok=True)
        f.write_bytes(urllib.request.urlopen(DOC, timeout=120).read())
    if hashlib.sha256(f.read_bytes()).hexdigest() != SHA256:
        sys.exit(f'{f}: sha256 differs from {SHA256}')
    tbls = tables(zipfile.ZipFile(f).read('word/document.xml').decode('utf-8'))
    leg = next(t for t in tbls if t and t[0][:2] == ['Act', 'Number and year'])
    amd = next(t for t in tbls if t and t[0][:2] == ['Provision affected', 'How affected'])
    notes, acts = [], {}
    for r in leg[1:]:
        if not any(r):
            continue
        act, num, assent, comm, trans = (r + [''] * 5)[:5]
        acts[num] = (act, comm)
        bits = [f'Number and year: {num}' if num else '', f'Assent: {assent}' if assent else '',
                f'Commencement: {comm}' if comm else '',
                f'Application, saving and transitional provisions: {trans}' if trans else '']
        notes.append({'provision': act, 'note': 'Endnote 3 (legislation history): ' + '; '.join(b for b in bits if b),
                      'source': SOURCE})
    status = []
    for r in amd[1:]:
        if len(r) < 2 or not r[1]:
            continue
        notes.append({'provision': r[0], 'note': 'Endnote 4 (amendment history): ' + r[1], 'source': SOURCE})
        m = re.match(r'rep (No\. \d+, \d{4})$', r[1])
        if m:
            act, comm = acts[m.group(1)[4:]]
            status.append({'provision': r[0], 'state': 'repealed', 'by': f'{act} (No. {m.group(1)[4:]})',
                           'date': day(comm), 'source': SOURCE})
    if len(acts) != 9 or not status:
        sys.exit(f'{len(acts)} rows in the legislation history, {len(status)} repealed provisions')
    d = Path('constitution')
    (d / 'notes.json').write_text(json.dumps({'status': status, 'notes': notes}, ensure_ascii=False, indent=2) + '\n',
                                  encoding='utf-8', newline='\n')
    rd = d / 'README.md'
    t = rd.read_text(encoding='utf-8')
    if LINE not in t:
        rd.write_text(t.rstrip('\n') + '\n\n' + LINE, encoding='utf-8', newline='\n')
    print(f'{len(acts)} Acts, {len(notes) - len(acts)} amendment rows, {len(status)} repealed')

    if a.commit:
        git = lambda *x, env=None: subprocess.run(['git', *x], check=True, capture_output=True,
                                                  env=env).stdout.decode('utf-8').strip()
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        when = max(now, dt.datetime.fromisoformat(git('log', '-1', '--format=%cI')) + dt.timedelta(seconds=1))
        env = dict(os.environ, GIT_AUTHOR_NAME='Lexifina', GIT_AUTHOR_EMAIL='australia-law@lexifina.com',
                   GIT_AUTHOR_DATE=when.isoformat(), GIT_COMMITTER_DATE=when.isoformat())
        git('add', '--sparse', 'constitution/notes.json', 'constitution/README.md', 'tools/constitution/notes.py')
        msg = ('Constitution: the Register\'s endnotes in constitution/notes.json\n\n'
               'The legislation history (Endnote 3) and amendment history (Endnote 4) of the latest compilation\n'
               '(C2013Q00005, in force from 29 July 1977), row by row as the Register prints them, and s 127 as\n'
               'repealed by the Constitution Alteration (Aboriginals) 1967 from 10 August 1967.\n\n'
               'tools/constitution/notes.py recreates this commit.\n\n'
               f'Kind: documentation\nIn-force: 1977-07-29\nSource: {SOURCE}\nSource-sha256: {SHA256}\n')
        git('-c', 'user.name=Lexifina', '-c', 'user.email=australia-law@lexifina.com', 'commit', '-q', '-m', msg,
            env=env)
        print(git('log', '-1', '--format=%H'))


if __name__ == '__main__':
    main()
