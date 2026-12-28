#!/usr/bin/env python3
"""Look up and extract dealer ECU software from every archived GlobalTIS SPS database.

    python3 -m tools.sps models astra            which databases know a model, and which systems they cover
    python3 -m tools.sps show astra-h --system CIM    ECU releases of a model (add --files for flashable ones only)
    python3 -m tools.sps find 13250221           part number, software number, file name or hardware id, anywhere
    python3 -m tools.sps extract 2011 8061913 out/    unpack the files of one ECU release (or a NA part number)
    python3 -m tools.sps verify                  re-check every archived file against the database checksums
"""
import argparse, gzip, hashlib, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / 'sps'
sys.path.insert(0, str(ROOT))
from build_index import rows  # noqa: E402

SNAPS = ['2010', '2011', 'ga-2010', 'ga-2011', 'da-2011', 'na-2008', 'na-2009']


def is_na(s):
    return s.startswith('na-')


def ecu_line(s, r):
    return (f"{s:8} {r['ECUID']:>9}  {r['RELEASEDATE']}  {r['SYSTEM'].split(' | ')[0]:8} files={r['N_MODULES']:<3} "
            f"{r['PART_IDENTS'][:60]:60}  hw={r['HARDWARE'][:60]}  {r['MODULE_NAMES'][:70]}")


def models(a):
    for s in SNAPS:
        if is_na(s):
            continue
        for r in rows(ROOT / s / 'index', 'models'):
            if a.text.lower() in r['MODEL'].lower():
                print(f"{s:8} {r['MAKE']:20} {r['MODEL']:22} {r['N_ECUS']:>6} releases {r['N_BLOBS']:>5} files  {r['SYSTEMS']}")


def show(a):
    for s in [a.db] if a.db else SNAPS:
        if is_na(s):
            continue
        for r in rows(ROOT / s / 'index', 'ecus'):
            names = {m.split(':', 1)[1].lower() for m in r['MODELS'].split('; ') if ':' in m}
            if a.model.lower() not in names or (a.files and r['N_MODULES'] == '0'):
                continue
            if a.system and a.system.lower() not in {x.split(' | ')[0].lower() for x in r['SYSTEM'].split('; ')}:
                continue
            print(ecu_line(s, r))


def find(a):
    t = a.text.lower()
    for s in SNAPS:
        if is_na(s):
            for r in rows(ROOT / s / 'index', 'calibrations'):
                if t in r['PART_NO'] or t in r['FILENAME'].lower() or t in r['END_ITEMS'].split():
                    print(f"{s:8} {r['PART_NO']:>9}  {r['FILENAME']:16} {r['SIZE']:>8}  {r['CONTROLLERS'][:60]}  {r['MODEL_YEARS']}  {r['DESCRIPTION'][:80]}")
            continue
        for r in rows(ROOT / s / 'index', 'ecus'):
            if any(t in r[k].lower() for k in ('PART_IDENTS', 'MODULE_NAMES', 'HARDWARE')) or t == r['ECUID']:
                print(ecu_line(s, r))


def extract(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if is_na(a.db):
        todo = [(r['PART_NO'], r['FILENAME'] or r['PART_NO'] + '.bin')
                for r in rows(ROOT / a.db / 'index', 'calibrations') if r['PART_NO'] == a.id]
    else:
        todo = [x for r in rows(ROOT / a.db / 'index', 'ecus') if r['ECUID'] == a.id and r['MODULE_IDS']
                for x in zip(r['MODULE_IDS'].split(','), r['MODULE_NAMES'].split('; '))]
    if not todo:
        sys.exit(f'{a.db} {a.id}: not found, or the database lists it without files')
    names = [n for _, n in todo]
    for i, n in todo:
        n = f'{i}_{n}' if names.count(n) > 1 else n  # some releases use one name for several files
        b = gzip.decompress((ROOT / a.db / 'blobs' / i).read_bytes())
        p = out / re.sub(r'[/\\]', '_', n)
        p.write_bytes(b)
        print(f'{p}  {len(b)} bytes')


def verify(a):
    bad = 0
    for s in SNAPS:
        n, seen = 0, set(os.listdir(ROOT / s / 'blobs'))
        if is_na(s):
            for r in rows(ROOT / s / 'manifests', 'Calibration_Files'):
                p, want = r['Calibration_Part_No'], r['Calibration_File'].strip('<>').split(':')
                b = (ROOT / s / 'blobs' / p).read_bytes()
                gzip.decompress(b)  # CRC check; na-2008 has no MD5 of its own
                bad += len(want) == 3 and hashlib.md5(b).hexdigest() != want[2]
                seen.discard(p); n += 1
        else:
            for r in rows(ROOT / s / 'manifests', 'SPS_BLOBS'):
                b = (ROOT / s / 'blobs' / r['MODULEID']).read_bytes()
                bad += hashlib.md5(b).hexdigest() != r['BLOBCHECKSUM'].lower() or len(b) != int(r['BLOBSIZE'])
                seen.discard(r['MODULEID']); n += 1
        bad += len(seen)
        short = [r['TABLE'] for r in rows(ROOT / s, 'export_report') if r['DB_ROWS'] != r['EXPORTED_ROWS']]
        bad += len(short)
        print(f'{s:8} {n:>6} files checked, {len(seen)} strays, {len(short)} short tables')
    print('ALL OK' if not bad else f'{bad} PROBLEMS')
    sys.exit(bool(bad))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('models'); c.add_argument('text'); c.set_defaults(f=models)
    c = sub.add_parser('show'); c.add_argument('model'); c.add_argument('--system'); c.add_argument('--db', choices=SNAPS)
    c.add_argument('--files', action='store_true'); c.set_defaults(f=show)
    c = sub.add_parser('find'); c.add_argument('text'); c.set_defaults(f=find)
    c = sub.add_parser('extract'); c.add_argument('db', choices=SNAPS); c.add_argument('id'); c.add_argument('out'); c.set_defaults(f=extract)
    c = sub.add_parser('verify'); c.set_defaults(f=verify)
    a = p.parse_args()
    try:
        a.f(a)
    except BrokenPipeError:
        os._exit(0)


if __name__ == '__main__':
    main()
