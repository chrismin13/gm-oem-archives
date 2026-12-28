#!/usr/bin/env python3
"""Build the browsable indexes of one SPS snapshot from its manifests.

    python3 -I sps/build_index.py sps/2011            (or any other sps/<snapshot>)
    python3 -I sps/build_index.py sps/*-20?? sps/20??

The manifests stay the faithful copy of the database; this only joins them.
Vehicles the dealer cannot pick in the menu exist only in the as-built tables
(GM's record of what each car left the factory with). Their system comes from
those tables and their model from decoding the VIN prefix with GM's own vehicle
catalogue (globaltis/vc-2011). Without this step ~2,800 (2010) and ~3,800 (2011)
ECU rows would have no system and no model.
"""
import csv, gzip, io, os, re, subprocess, sys
from collections import Counter, defaultdict

csv.field_size_limit(1 << 30)
SPS = os.path.dirname(os.path.abspath(__file__))
VC = os.path.join(os.path.dirname(SPS), 'globaltis', 'vc-2011', 'manifests')
LANGS = ('en_GB', 'en_US', 'en')
GZ_OVER = 20_000_000


def rows(d, name):
    """Yield dicts from <d>/<name>.tsv, .tsv.gz or .tsv.zst; nothing if absent."""
    p = os.path.join(d, name + '.tsv')
    if os.path.exists(p):
        f = open(p, encoding='utf-8', newline='')
    elif os.path.exists(p + '.gz'):
        f = gzip.open(p + '.gz', 'rt', encoding='utf-8', newline='')
    elif os.path.exists(p + '.zst'):
        f = io.TextIOWrapper(subprocess.Popen(['zstd', '-dc', p + '.zst'], stdout=subprocess.PIPE).stdout,
                             encoding='utf-8', newline='')
    else:
        return
    with f:
        yield from csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)


def write(path, header, data):
    buf = io.StringIO()
    w = csv.writer(buf, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\', lineterminator='\n')
    w.writerow(header)
    w.writerows(data)
    b = buf.getvalue().encode('utf-8')
    for p in (path, path + '.gz'):
        if os.path.exists(p):
            os.remove(p)
    if len(b) > GZ_OVER:
        path, b = path + '.gz', gzip.compress(b, 9, mtime=0)
    with open(path, 'wb') as f:
        f.write(b)


def num(s):
    return (0, int(s), '') if s.isdigit() else (1, 0, s)


def english(d, name, key, text):
    """key -> best English text of a per-language table."""
    got = {}
    for r in rows(d, name):
        lang = r['LANGUAGEID']
        rank = LANGS.index(lang) if lang in LANGS else 9
        if r[key] not in got or rank < got[r[key]][0]:
            got[r[key]] = (rank, text(r))
    return {k: v[1] for k, v in got.items()}


class VinDecoder:
    """VIN prefix -> model names, using GM's vehicle catalogue."""
    YEAR = {c: y for y, c in enumerate('PRSTVWXY123456789ABCDEFGH', 1993)}

    def __init__(self):
        lab = {r['LABEL_ID']: r['LABEL'] for r in rows(VC, 'VCRLABEL') if r['LANGUAGE_ID'] == '0'}
        val = {(r['DOMAIN_ID'], r['VALUE_ID']): lab.get(r['VALUE_LABEL'], '') for r in rows(VC, 'VCRVALUE')}
        el = defaultdict(lambda: defaultdict(set))
        for r in rows(VC, 'VCRVIN'):
            if r['DOMAIN_ID'] == '6':
                el[r['STRUCTURE_ID']][r['VIN_ELEMENT']].add(val.get(('6', r['VALUE_ID']), ''))
        self.s = defaultdict(list)
        for r in rows(VC, 'VINSTRUCTURE'):
            if r['DOMAIN_ID'] == '6':
                wmi = val.get(('5', r['WMI_ID']), '')
                self.s[wmi].append((int(r['MODEL_YEAR_ID']), int(r['POSITION_FROM']), int(r['POSITION_TO']),
                                    el[r['STRUCTURE_ID']]))

    def __call__(self, wmi, v4to9, year):
        y, out = self.YEAR.get(year), set()
        vin = '???' + v4to9
        hits = [(abs(sy - y) if y else 0, els[vin[a - 1:b]]) for sy, a, b, els in self.s.get(wmi, ())
                if vin[a - 1:b] in els]
        if hits:  # the exact model year if the catalogue has it, else the nearest one
            best = min(h[0] for h in hits)
            for dist, names in hits:
                if dist == best:
                    out |= names
        return out


def build_sps(snap):
    man, vindir, out = (os.path.join(snap, x) for x in ('manifests', 'vin', 'index'))
    os.makedirs(out, exist_ok=True)
    model = english(man, 'SPS_MODELDESCRIPTION', 'MODELCODE', lambda r: r['DESCRIPTION'])
    ctrl = english(man, 'SPS_CONTROLLER', 'CONTROLLERID', lambda r: r['SHORTDESCR'] + ' | ' + r['DESCRIPTION'])
    func = {r['FUNCTIONID']: r['CONTROLLERID'] for r in rows(man, 'SPS_FUNCTION')}
    make = {r['SALESMAKECODE']: r['SALESMAKE'] for r in rows(man, 'SPS_SALESMAKE')}

    def system(r):
        cid = r.get('CONTROLLERID') or func.get(r.get('FUNCTIONID', ''), '')
        return ctrl.get(cid, cid)

    # VEHICLEID -> (systems, models, where from)
    veh = {}
    nveh = Counter()
    for r in rows(man, 'SPS_VEHICLE'):
        m = (make.get(r['SALESMAKECODE'], r['SALESMAKECODE']), r['MODELCODE'], model.get(r['MODELCODE'], r['MODELCODE']))
        veh[r['VEHICLEID']] = ({system(r)}, {m}, 'catalogue')
        nveh[m] += 1

    # as-built vehicles: needs the local-only per-car tables; the result is kept in index/asbuilt_vehicles.tsv
    abfile = os.path.join(out, 'asbuilt_vehicles.tsv')
    if os.path.isdir(vindir):
        vci = defaultdict(set)
        for r in rows(man, 'SPS_ASBUILT_VEHICLE'):
            vci[r['VCI']].add(r['VEHICLEID'])
        desc = {r['VINDESCID']: (r['WMI'].strip(), r['VIN_4TO8'].strip() + r['VIN_9'].strip(), r['VIN_10'].strip())
                for r in rows(man, 'SPS_ASBUILT_VINDESCRIPTION')}
        vin = {r['VINID']: r['VINDESCID'] for r in rows(vindir, 'SPS_ASBUILT_VIN')}
        cars = defaultdict(Counter)
        for r in rows(vindir, 'SPS_ASBUILT_VCI'):
            for v in vci.get(r['VCI'], ()):
                cars[v][(system(r), vin.get(r['VINID']))] += 1
        dec, cache, ab = VinDecoder(), {}, []
        for v, c in cars.items():
            sysn, wmi, prefix, years, models = set(), set(), set(), set(), set()
            n = 0
            for (s, d), k in c.items():
                sysn.add(s)
                if d not in desc:  # VINID 0: a configuration GM stored without any car
                    continue
                n += k
                w, p, y = desc[d]
                if (w, p, y) not in cache:
                    cache[w, p, y] = dec(w, p, y)
                models |= cache[w, p, y]
                prefix.add(w + p[:3])
                years.add(str(VinDecoder.YEAR.get(y, y)))
            ab.append((v, '; '.join(sorted(sysn)), '; '.join(sorted(models)), ' '.join(sorted(prefix)),
                       ' '.join(sorted(years)), n))
        write(abfile, ('VEHICLEID', 'SYSTEM', 'MODELS', 'VIN_PREFIXES', 'MODEL_YEARS', 'N_CARS'),
              sorted(ab, key=lambda r: num(r[0])))
    for r in rows(out, 'asbuilt_vehicles'):
        if r['VEHICLEID'] not in veh:
            names = [x for x in r['MODELS'].split('; ') if x] or \
                    ([f"VIN {x}" for x in r['VIN_PREFIXES'].split()] or ['no car recorded'])
            veh[r['VEHICLEID']] = (set(r['SYSTEM'].split('; ')), {('as-built', '', x) for x in names}, 'as-built')

    ecu = defaultdict(lambda: [set(), set(), set()])  # ECUID -> systems, models, sources
    fitted = defaultdict(set)  # model -> systems; per vehicle, because some ECU rows are shared between systems
    for r in rows(man, 'SPS_CONFIGURATION'):
        v = veh.get(r['VEHICLEID'])
        e = ecu[r['ECUID']]
        if v:
            e[0].update(v[0]); e[1].update(v[1]); e[2].add(v[2])
            for m in v[1]:
                fitted[m].update(x.split(' | ')[0] for x in v[0])
    desc = {r['ECUID']: r for r in rows(man, 'SPS_ECUDESCRIPTION')}
    ident, hw, mods, meta, users = defaultdict(list), defaultdict(set), defaultdict(list), {}, defaultdict(set)
    for r in rows(man, 'SPS_ECUSOFTWARE'):
        ident[r['ECUID']].append(f"{r['IDENTTYPE']}={r['IDENTVALUE']}")
    hwname = {r['HWID']: r['HWNAME'] for r in rows(man, 'SPS_HWDESCRIPTION')}
    for r in rows(man, 'SPS_HARDWARE'):
        hw[r['ECUID']].add(hwname.get(r['HWID'], r['HWID']))
    for r in rows(man, 'SPS_MODULES'):
        mods[r['ECUID']].append((int(r['MODULEORDER'] or 0), r['MODULEID'], r['MODULENAME']))
        meta.setdefault(r['MODULEID'], r)
        users[r['MODULEID']].add(r['ECUID'])
    blobs = {r['MODULEID']: r for r in rows(man, 'SPS_BLOBS')}
    label = lambda ms: '; '.join(sorted({f'{a}:{n}' for a, _, n in ms}))

    data = []
    for e in sorted(set(desc) | set(ecu), key=num):
        s, m, src = ecu[e] if e in ecu else (set(), set(), set())
        d, ml = desc.get(e, {}), sorted(mods.get(e, ()))
        data.append((e, '; '.join(sorted(s)), d.get('RELEASEDATE', ''), d.get('VALIDFROM', ''), d.get('VALIDTO', ''),
                     len(ml), ','.join(x[1] for x in ml), '; '.join(x[2] for x in ml), ','.join(ident.get(e, ())),
                     len(m), label(m), '+'.join(sorted(src, reverse=True)), '; '.join(sorted(hw.get(e, ())))))
    write(os.path.join(out, 'ecus.tsv'), ('ECUID', 'SYSTEM', 'RELEASEDATE', 'VALIDFROM', 'VALIDTO', 'N_MODULES',
          'MODULE_IDS', 'MODULE_NAMES', 'PART_IDENTS', 'N_MODELS', 'MODELS', 'SOURCE', 'HARDWARE'), data)
    unresolved = sum(1 for r in data if not r[1])

    data = []
    for i in sorted(blobs, key=num):
        s, m = set(), set()
        for e in users.get(i, ()):
            s |= ecu[e][0] if e in ecu else set()
            m |= ecu[e][1] if e in ecu else set()
        b, mm = blobs[i], meta.get(i, {})
        data.append((i, mm.get('MODULENAME', ''), mm.get('MODULETYPE', ''), b['BLOBSIZE'], b['BLOBCHECKSUM'],
                     f'blobs/{i}', len(users.get(i, ())), len(m), label(m), '; '.join(sorted(s))))
    write(os.path.join(out, 'modules.tsv'), ('MODULEID', 'MODULENAME', 'MODULETYPE', 'BLOBSIZE', 'CHECKSUM', 'BLOB_PATH',
          'N_ECUS', 'N_MODELS', 'MODELS', 'SYSTEMS'), data)

    agg = defaultdict(lambda: [set(), set()])
    for e, (s, m, _) in ecu.items():
        for k in m:
            agg[k][0].add(e)
            agg[k][1].update(x[1] for x in mods.get(e, ()) if x[1] in blobs)
    for k in nveh:
        agg[k]
    write(os.path.join(out, 'models.tsv'), ('MAKE', 'MODELCODE', 'MODEL', 'N_VEHICLE_ROWS', 'N_ECUS', 'N_BLOBS', 'SYSTEMS'),
          [(*k, nveh[k], len(a[0]), len(a[1]), ' '.join(sorted(fitted[k]))) for k, a in sorted(agg.items(), key=lambda x: (x[0][0], x[0][2]))])
    print(f'{os.path.basename(snap)}: {len(blobs)} files, {len(set(desc) | set(ecu))} ECU rows, {len(agg)} models, '
          f'{unresolved} ECU rows without a system')


def build_na(snap):
    """North American schema: part-number based, keyed by VIN characters instead of model names."""
    man, vindir, out = (os.path.join(snap, x) for x in ('manifests', 'vin', 'index'))
    os.makedirs(out, exist_ok=True)
    en = lambda r: r['Language_Code'] == '1033'
    year = VinDecoder.YEAR
    cname = {}
    for r in rows(man, 'Controller_Description'):
        if en(r):
            cname.setdefault(r['Controller_Id'], f"{r['Controller_Name'].strip()} | {r['Description'].strip()}")
    text = {r['Description_Id']: ' '.join((r['Short_Description'].strip() + ' ' + r['Rep_Description'].strip()).split())
            for r in rows(man, 'Part_Description') if en(r)}
    eil, about = defaultdict(set), defaultdict(set)
    for r in rows(man, 'EIL'):
        eil[r['End_Item_No']].add(r['Calibration_Part_No'])
    newest = defaultdict(set)
    for r in rows(man, 'COP'):
        for k in ('Origin_Part_No', 'Old_Part_No'):
            newest[r[k]].add(r['New_Part_No'])
        about[r['New_Part_No']].add(text.get(r['Description_Id'], ''))
    vci = {r['VCI']: r['Origin_Part_No_String'].strip().split(',') for r in rows(man, 'VCI_Origin_Members_String')}

    # which calibrations a vehicle configuration (VCI) leads to, following part supersession
    def calibrations(v):
        todo, seen, cal = list(vci.get(v, ())), set(), set()
        while todo:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            cal |= eil.get(p, {p})
            todo += newest.get(p, ())
        return cal

    abfile = os.path.join(out, 'asbuilt_configurations.tsv')
    if os.path.isdir(vindir):
        ident = {r['VIN_Id']: (r['VIN_1To8'].strip(), r['VIN_10'].strip()) for r in rows(man, 'VCI_AsBuilt_Id')}
        n = Counter()
        for r in rows(vindir, 'VCI_AsBuilt_String'):
            w, y = ident.get(r['VIN_Id'], ('?', '?'))
            for c, v in zip(r['Controller_Id_String'].strip().split(','), r['VCI_String'].strip().split(',')):
                n[v, c, w, y] += 1
        write(abfile, ('VCI', 'CONTROLLER', 'VIN_1TO8', 'MODEL_YEAR', 'N_CARS'),
              [(v, cname.get(c, c), w, year.get(y, y), k) for (v, c, w, y), k in sorted(n.items(), key=lambda x: (num(x[0][0]), x[0]))])
    used = defaultdict(lambda: [set(), set(), set()])
    cache = {}

    def use(v, controller, prefix, yr):
        if v not in cache:
            cache[v] = calibrations(v)
        for c in cache[v]:
            used[c][0].add(controller); used[c][1].add(prefix); used[c][2].add(str(yr))

    for r in rows(out, 'asbuilt_configurations'):
        use(r['VCI'], r['CONTROLLER'], r['VIN_1TO8'][:5], r['MODEL_YEAR'])
    sup = []
    for r in rows(man, 'Supported_Controllers'):
        c, y = cname.get(r['Controller_Id'], r['Controller_Id']), year.get(r['Model_Year'], r['Model_Year'])
        sup.append((y, r['Make'], r['Line'], r['Series'], r['Engine'], r['RPO_Code'].strip(' ~'), c, r['Vci']))
        if r['Vci'] not in ('', '0'):
            use(r['Vci'], c, f"??{r['Make']}{r['Line']}{r['Series']}", y)
    write(os.path.join(out, 'supported_controllers.tsv'), ('MODEL_YEAR', 'VIN3_MAKE', 'VIN4_LINE', 'VIN5_SERIES',
          'VIN8_ENGINE', 'RPO', 'CONTROLLER', 'VCI'), sorted(sup, key=lambda r: tuple(map(str, r))))
    ends = defaultdict(set)
    for e, cs in eil.items():
        for c in cs:
            ends[c].add(e)
    data = []
    for r in rows(man, 'Calibration_Files'):
        p = r['Calibration_Part_No']
        b = open(os.path.join(snap, 'blobs', p), 'rb').read()
        name = b[10:b.index(b'\0', 10)].decode('latin-1') if b[3] & 8 else ''
        u = used.get(p, (set(), set(), set()))
        info = {x for q in ends[p] | {p} for x in about.get(q, ()) if x}
        data.append((p, name, len(gzip.decompress(b)), f'blobs/{p}', '; '.join(sorted(u[0])), ' '.join(sorted(u[2])),
                     ' '.join(sorted(u[1])), ' '.join(sorted(ends[p], key=num)), ' / '.join(sorted(info))))
    write(os.path.join(out, 'calibrations.tsv'), ('PART_NO', 'FILENAME', 'SIZE', 'BLOB_PATH', 'CONTROLLERS', 'MODEL_YEARS',
          'VIN_PREFIXES', 'END_ITEMS', 'DESCRIPTION'), sorted(data, key=lambda r: num(r[0])))
    print(f'{os.path.basename(snap)}: {len(data)} files, {sum(1 for r in data if not r[4])} without a known controller, '
          f'{sum(1 for r in data if not r[4] and not r[8])} of them without any description')


if __name__ == '__main__':
    for a in sys.argv[1:]:
        a = os.path.abspath(a)
        (build_na if os.path.exists(a + '/manifests/Calibration_Files.tsv') else build_sps)(a)
