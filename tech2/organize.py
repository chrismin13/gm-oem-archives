#!/usr/bin/env python3
"""Lay out every Tech2 / Tech1 software version of the GlobalTIS software-download databases.

    python3 -I tech2/organize.py <exp_dir>

<exp_dir> holds TbExport output of the databases in SOURCES. Per version:
  <version>/blobs/<file>        language-neutral + English files (what tools/tech2_db.py reads)
  <version>/lang/<XX>/<file>    the other languages
  <version>/manifest.tsv        every file with sizes, checksum and database fields
Files are stored as the database holds them (gzip). Each is checked against the database MD5.
A version that is in two databases must be identical in both.
"""
import csv, gzip, hashlib, os, sys

csv.field_size_limit(1 << 30)
HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = [  # export folder, table prefix, folder name for a version
    ('tech2-io-2010', 'SD', lambda app, v: 'saab-esp-1.000' if 'SAAB' in app else v),
    ('tech2-io-2011', 'SD', lambda app, v: 'saab-esp-1.000' if 'SAAB' in app else v),
    ('tech2-gt-2010a', 'SD', lambda app, v: 'gt-hhr-' + v),
    ('tech2-gt-2010b', 'SD', lambda app, v: 'gt-hhr-' + v),
    ('tech1', 'SDT1', lambda app, v: 'tech1/' + {'Opel/Vauxhall': 'opel', 'Isuzu Motors': 'isuzu'}.get(app, 'nao')
     + '-' + v.lower().replace('opel ', '').replace(' ', '-')),
]


def rows(p):
    with open(p, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def main():
    versions = []
    for src, pre, name in SOURCES:
        t = lambda n: rows(f'{sys.argv[1]}/{src}/manifests/{pre}_{n}.tsv')
        apps = {r['APPLICATION_ID']: r['APPLICATION_DESC'].strip() for r in t('APPLICATIONS')}
        files = {r['FILE_ID']: (i, r) for i, r in enumerate(t('FILES'))}
        members = t('VERSION_FILES')
        for v in t('VERSIONS'):
            d = name(apps[v['APPLICATION_ID']], v['VERSION_NO'].strip())
            out, missing = [], []
            for m in members:
                if m['VERSION_ID'] != v['VERSION_ID']:
                    continue
                lang = m['LANGUAGE_ID'].strip()
                if m['FILE_ID'] not in files:
                    missing.append(f"{m['FILE_ID']}({lang})")
                    continue
                i, f = files[m['FILE_ID']]
                b = open(f'{sys.argv[1]}/{src}/blobdata/{pre}_FILES/{i}', 'rb').read()
                if hashlib.md5(b).hexdigest() != f['MD5'].strip().lower():
                    sys.exit(f"{src}: file {m['FILE_ID']} does not match the database MD5")
                raw = gzip.decompress(b)
                fn = f['FILE_NAME'].strip()
                rel = f'blobs/{fn}' if lang in ('', 'EN') else f'lang/{lang}/{fn}'
                p = f'{HERE}/{d}/{rel}'
                os.makedirs(os.path.dirname(p), exist_ok=True)
                if os.path.exists(p) and open(p, 'rb').read() != b:
                    sys.exit(f'{p}: two different files for one path')
                open(p, 'wb').write(b)
                out.append((fn, len(b), len(raw), hashlib.sha256(raw).hexdigest(), lang, rel, f['FILE_TYPE'].strip(),
                            f['PAGE_NO'].strip(), f['BLOCK_NO'].strip(), f['MEMORY_ADDRESS'].strip(), f['REVISION'].strip()))
            with open(f'{HERE}/{d}/manifest.tsv', 'w', newline='\n') as f:
                f.write('filename\tgz_bytes\traw_bytes\traw_sha256\tlanguage\tpath\tfile_type\tpage_no\tblock_no\tmemory_address\trevision\n')
                for r in sorted(out, key=lambda r: (r[4] not in ('', 'EN'), r[4] if r[4] != 'EN' else '', r[0])):
                    f.write('\t'.join(map(str, r)) + '\n')
            versions.append((d, v['VERSION_DATE'].split(' ')[0], apps[v['APPLICATION_ID']], len(out), src, ' '.join(missing)))
    with open(f'{HERE}/versions.tsv', 'w', newline='\n') as f:
        f.write('folder\tdate\tapplication\tfiles\tsource_export\tfiles_missing_in_database\n')
        for r in sorted(versions):
            f.write('\t'.join(map(str, r)) + '\n')
    print(f'{len({v[0] for v in versions})} versions from {len(SOURCES)} databases, all files match their database MD5')


if __name__ == '__main__':
    main()
