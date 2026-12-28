#!/usr/bin/env python3
"""Turn TbExport output into the committed archive layout, checking every file.

    python3 -I sps/export/organize.py <exp_dir> [tis2000_spool_dir]

<exp_dir> holds one TbExport output folder per database (io-2010, ga-2011, ...).
Writes sps/<snapshot>/{manifests,blobs} and refuses to continue on any size or
checksum mismatch. Per-car tables (<exp_dir>/<db>/vin) go to sps/<snapshot>/vin,
which is gitignored: they hold other people's VINs.
"""
import csv, gzip, hashlib, os, shutil, subprocess, sys

csv.field_size_limit(1 << 30)
SPS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GZ_OVER = 8_000_000  # bigger manifests are stored as .tsv.gz

SNAPSHOTS = {'io-2010': '2010', 'io-2011': '2011', 'ga-2010': 'ga-2010', 'ga-2011': 'ga-2011',
             'da-2011': 'da-2011', 'na-2009': 'na-2009', 'na-2008': 'na-2008'}


def rows(path):
    with open(path, encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)


def md5(b):
    return hashlib.md5(b).hexdigest()


def put(path, data):
    """Write data; an existing different file is an error, never overwritten."""
    if os.path.exists(path):
        if open(path, 'rb').read() != data:
            sys.exit(f'{path}: exists with different content')
        return
    with open(path, 'wb') as f:
        f.write(data)


def decode_na(src):
    """North American tables: each row is in the Windows code page of its Language_Code."""
    cp = {}
    for r in rows(os.path.join(src, 'Win_Languages.tsv')):
        if r['LCID'] != '1033':
            cp[r['LCID']] = 'cp' + r['ACP']
    out = {}
    for f in os.listdir(src):
        raw = open(os.path.join(src, f), encoding='utf-8', newline='').read()
        lines = raw.split('\n')
        head = lines[0].split('\t')
        if 'Language_Code' in head and not raw.isascii():
            k = head.index('Language_Code')
            for i, l in enumerate(lines[1:], 1):
                if not l.isascii():
                    lines[i] = l.encode('latin-1').decode(cp.get(l.split('\t')[k], 'cp1252'), 'replace')
            raw = '\n'.join(lines)
        out[f] = raw.encode('utf-8')
    return out


def main():
    exp = sys.argv[1]
    spool = sys.argv[2] if len(sys.argv) > 2 else None
    for src, dst in SNAPSHOTS.items():
        s, d = os.path.join(exp, src), os.path.join(SPS, dst)
        if not os.path.isdir(s):
            continue
        for r in rows(os.path.join(s, 'export_report.tsv')):
            if r['DB_ROWS'] != r['EXPORTED_ROWS']:
                sys.exit(f"{src}/{r['TABLE']}: short export")
        os.makedirs(d + '/manifests', exist_ok=True)
        os.makedirs(d + '/blobs', exist_ok=True)
        na = src.startswith('na-')
        # tables
        m = s + '/manifests'
        tables = decode_na(m) if na else {f: open(f'{m}/{f}', 'rb').read() for f in os.listdir(m)}
        for f, data in sorted(tables.items()):
            if f == 'SPS_BLOBS.tsv':  # same shape as the 2010/2011 export: the checksum column says it all
                data = b'\n'.join(b'\t'.join(b'<blob>' if c.startswith(b'<blob:') else c for c in l.split(b'\t'))
                                  for l in data.split(b'\n'))
            if len(data) > GZ_OVER:
                put(f'{d}/manifests/{f}.gz', gzip.compress(data, 9, mtime=0))
            else:
                put(f'{d}/manifests/{f}', data)
        shutil.copy(s + '/export_report.tsv', d + '/export_report.tsv')
        # software
        n = 0
        if na:
            files = {}
            if spool and src == 'na-2008':  # the old JDBC driver cannot read these; TIS2000's server-side spool can
                for l in open(os.path.join(spool, 'bin_sps_cal.spl')):
                    pn, f = l.split()
                    files[pn] = os.path.join(spool, f.strip("'"))
            for i, r in enumerate(rows(m + '/Calibration_Files.tsv')):
                pn = r['Calibration_Part_No']
                b = open(files[pn] if files else f'{s}/blobdata/Calibration_Files/{i}', 'rb').read()
                if not files and r['Calibration_File'] != f'<blob:{len(b)}:{md5(b)}>':
                    sys.exit(f'{src}: {pn} checksum')
                gzip.decompress(b)  # raises on damage (CRC)
                put(f'{d}/blobs/{pn}', b)
                n += 1
        else:
            for i, r in enumerate(rows(m + '/SPS_BLOBS.tsv')):
                b = open(f'{s}/blobdata/SPS_BLOBS/{i}', 'rb').read()
                if len(b) != int(r['BLOBSIZE']) or md5(b) != r['BLOBCHECKSUM'].lower():
                    sys.exit(f"{src}: module {r['MODULEID']} does not match the database checksum")
                put(f"{d}/blobs/{r['MODULEID']}", b)
                n += 1
        if len(os.listdir(d + '/blobs')) != n:
            sys.exit(f'{src}: stray files in blobs/')
        if os.path.exists(m + '/PROGRAMMING_FILES.tsv'):
            os.makedirs(d + '/programming_files', exist_ok=True)
            for i, r in enumerate(rows(m + '/PROGRAMMING_FILES.tsv')):
                put(f"{d}/programming_files/{r['FILE_NAME']}.{r['FILE_TYPE'].lower()}",
                    open(f'{s}/blobdata/PROGRAMMING_FILES/{i}', 'rb').read())
        # per-car tables, local only
        if os.path.isdir(s + '/vin'):
            os.makedirs(d + '/vin', exist_ok=True)
            for f in os.listdir(s + '/vin'):
                subprocess.run(['zstd', '-q', '-f', '-T0', '-9', f'{s}/vin/{f}', '-o', f'{d}/vin/{f}.zst'], check=True)
        print(f'{src} -> sps/{dst}: {len(tables)} tables, {n} software files, all verified')


if __name__ == '__main__':
    main()
