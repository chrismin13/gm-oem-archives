#!/usr/bin/env python3
"""Lay out the non-SPS GlobalTIS databases from TbExport output.

    python3 -I globaltis/organize.py <exp_dir>

  <db>/manifests/<TABLE>.tsv     the tables
  <db>/files/...                 the files inside them, under their own names
  downloads/<year>/<description> <version>/<file>   the CDL tool-download store
Every file is checked against the size/MD5 that TbExport and, where present, GM recorded.
"""
import csv, gzip, hashlib, os, re, shutil, subprocess, sys

csv.field_size_limit(1 << 30)
HERE = os.path.dirname(os.path.abspath(__file__))
PLAIN = {  # db -> {table: (blob column, file name from row)}
    'sc-2010': {}, 'sc-2011': {}, 'svfb-2011': {}, 'vc-2010': {}, 'vc-2011': {}, 'vcr-2011': {},
    'rpo-2010': {}, 'rpo-2011': {}, 'swdl-languages': {}}
EXT = {'img/jpeg': '.jpg', 'image/jpeg': '.jpg', 'image/gif': '.gif', 'img/gif': '.gif', 'image/png': '.png', 'img/png': '.png'}
NAMES = {
    'HTML_INSTRUCTIONS': lambda r, c: f"instructions/{r['LANGUAGE']}/{r['INSTRUCTION_ID']}" + ('' if r['INSTRUCTION_ID'].endswith('.css') else '.html'),
    'INSTRUCTION_GRAPHICS': lambda r, c: f"instructions/graphics/{r['GRAPHIC_ID']}{EXT.get(r['GRAPHIC_MIMETYPE'], '')}",
    'NAVTABLES': lambda r, c: f"navtables/{r['ID']}",
    'SPS_JNLP': lambda r, c: f"sps-client/{r['JNLP_NAME']}" + ('.pack.gz' if c == 'JNLP_PACK200' else ''),
    'FEEDBACK_FORMS': lambda r, c: f"feedback/{r['FORM_NAME']}",
    'SVFB_FORMS': lambda r, c: r['NAME'], 'SVFB_GRAPHICS': lambda r, c: r['NAME'],
}


def rows(p):
    with open(p, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def md5(b):
    return hashlib.md5(b).hexdigest()


def put(p, b):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p) and open(p, 'rb').read() != b:
        sys.exit(f'{p}: two different files for one path')
    with open(p, 'wb') as f:
        f.write(b)


def main():
    exp = sys.argv[1]
    for db in PLAIN:
        s, d, n = f'{exp}/{db}', f'{HERE}/{db}', 0
        for t in sorted(os.listdir(s + '/manifests')):
            os.makedirs(d + '/manifests', exist_ok=True)
            shutil.copy(f'{s}/manifests/{t}', f'{d}/manifests/{t}')
            t = t[:-4]
            if not os.path.isdir(f'{s}/blobdata/{t}'):
                continue
            for i, r in enumerate(rows(f'{s}/manifests/{t}.tsv')):
                cols = [c for c, v in r.items() if v.startswith('<blob:')]
                for c in cols:
                    p = f'{s}/blobdata/{t}/{i}'
                    b = open(p if os.path.exists(p) else f'{p}.{c}', 'rb').read()
                    if r[c] != f'<blob:{len(b)}:{md5(b)}>':
                        sys.exit(f'{db}/{t}/{i}: checksum')
                    put(f'{d}/files/{NAMES[t](r, c)}', b)
                    n += 1
        shutil.copy(f'{s}/export_report.tsv', f'{d}/export_report.tsv')
        if os.path.isdir(s + '/vin'):
            os.makedirs(d + '/vin', exist_ok=True)
            for f in os.listdir(s + '/vin'):
                if f.endswith('.zst'):
                    shutil.copy(f'{s}/vin/{f}', f'{d}/vin/{f}')
                else:
                    subprocess.run(['zstd', '-q', '-f', '-9', f'{s}/vin/{f}', '-o', f'{d}/vin/{f}.zst'], check=True)
        print(f'{db}: {n} files')

    index = []
    for year in ('2010', '2011'):
        s = f'{exp}/cdl-{year}'
        os.makedirs(f'{HERE}/downloads/{year}/manifests', exist_ok=True)
        for t in os.listdir(s + '/manifests'):
            shutil.copy(f'{s}/manifests/{t}', f'{HERE}/downloads/{year}/manifests/{t}')
        shutil.copy(f'{s}/export_report.tsv', f'{HERE}/downloads/{year}/export_report.tsv')
        t = lambda n: rows(f'{s}/manifests/CDL_{n}.tsv')
        desc = {r['DESCRIPTION_ID']: r['TEXT'] for r in t('DESCRIPTIONS') if r['LOCALE'].startswith('en')}
        ver = {r['VERSION_ID']: r for r in t('VERSIONS')}
        of = {r['REF_FILE_ID']: r['REF_VERSION_ID'] for r in t('REL_VERSIONS_FILES')}
        meta = {r['FILE_ID']: r for r in t('VERSION_FILES')}
        for i, r in enumerate(t('BLOBS')):
            m, v = meta[r['REF_FILE_ID']], ver[of[r['REF_FILE_ID']]]
            b = open(f'{s}/blobdata/CDL_BLOBS/{i}', 'rb').read()
            gz = m['COMPRESSION'] == 'gzip'
            raw = gzip.decompress(b) if gz else b
            ok = len(raw) == int(m['FILE_SIZE']) and md5(raw) == m['CHKSUM']
            if not ok and r['DATA'] != f'<blob:{len(b)}:{md5(b)}>':
                sys.exit(f"cdl-{year}: file {m['FILE_ID']} damaged")
            name = re.sub(r'[^\w.,&()+ -]+', '-', f"{desc.get(v['REF_DESCRIPTION_ID'], 'file')} {v['VERSION_STRING']}").strip()
            rel = f"{year}/{name[:110].strip()} [{v['VERSION_ID']}]/{m['FILE_NAME']}" + ('.gz' if gz else '')
            put(f'{HERE}/downloads/{rel}', b)
            index.append((year, desc.get(v['REF_DESCRIPTION_ID'], ''), v['VERSION_STRING'], m['FILE_NAME'], len(raw), md5(raw),
                          'ok' if ok else f"GM lists {m['FILE_SIZE']} bytes, {m['CHKSUM']}", rel))
    with open(f'{HERE}/downloads/index.tsv', 'w', newline='\n') as f:
        f.write('db_year\tdescription\tversion\tfile\tsize\tmd5\tgm_checksum\tpath\n')
        for r in sorted(index):
            f.write('\t'.join(map(str, r)) + '\n')
    print(f"downloads: {len(index)} files, {sum(r[6] == 'ok' for r in index)} match GM's own checksum")


if __name__ == '__main__':
    main()
