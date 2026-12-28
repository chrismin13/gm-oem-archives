# GlobalTIS SPS software archive

Every **SPS (Service Programming System)** database from the GlobalTIS and TIS2000 installs we
have, exported in full. SPS is GM's dealer flashing database: the ECU software itself, plus the
tables that say which release fits which car and module.

| Folder | GM database | Date | Covers | Software files |
|---|---|---|---|---:|
| [`2010/`](2010/) | `t2w_spsiodb` (IO, International Operations) | 2010-10 | Opel/Vauxhall/Holden up to the Corsa-D generation, **incl. Astra-H** | 4,660 |
| [`2011/`](2011/) | `t2w_spsiodb` | 2011-12 | same, newer | 5,314 |
| [`ga-2010/`](ga-2010/) | `t2w_spsgadb` (Global A) | 2010-10 | Insignia, Astra-J, Meriva-B, Cruze, … | 6,653 |
| [`ga-2011/`](ga-2011/) | `t2w_spsgadb` | 2011-11 | same + Zafira-C, Ampera, Saab 9-5, Orlando, … | 12,619 |
| [`da-2011/`](da-2011/) | `t2w_spsdadb` (GM Daewoo) | 2011-11 | Antara, Captiva, Aveo, Epica, Spark, Suzuki Swift+, … | 2,567 |
| [`na-2009/`](na-2009/) | `t2w_spsnadb` (North America) | 2009-10 | US/Canada cars and trucks, model years 1993–2010 | 3,928 |
| [`na-2008/`](na-2008/) | `SPSNAODB` from TIS2000 | 2008-03 | same, older; 169 files differ from or are missing in `na-2009` | 2,831 |

38,572 files, 25,523 different ones. `2010` and `2011` keep their short names because tools use those paths.

## Finding things

```sh
python3 -m tools.sps models astra                  # which databases know a model, and its systems
python3 -m tools.sps show astra-h --system CIM --files
python3 -m tools.sps find 13265116                 # part / software / hardware number or file name
python3 -m tools.sps extract 2011 8061913 out/     # unpack one release
python3 -m tools.sps verify                        # re-check all files against the database checksums
```

## Layout of a snapshot

```
manifests/<TABLE>.tsv[.gz]   every table of the database, all columns (over 8 MB: gzipped)
blobs/<id>                   the software, exactly as stored (gzip); id = MODULEID, or the part number in na-*
index/                       joined, readable tables (below), made by build_index.py
export_report.tsv            per table: rows in the database, rows exported, column types
programming_files/           da-2011 only: two ZIPs the database keeps outside its blob table
vin/                         NOT in git: per-car tables, see "Left out of git"
```

Text in the manifests is UTF-8 with `\t`, `\n`, `\r`, `\\` escaped. NULL and empty both read as empty.

### Indexes

For `2010`, `2011`, `ga-*`, `da-*`:

- **`models.tsv`**: one row per make and model: releases, files and systems.
- **`ecus.tsv`**: one row per software release: system, dates, files, idents (`1=<part no>`,
  `2=<sw no>`, names in `SPS_IDENTDISPLAY`), all models, `HARDWARE` it may be flashed to, and `SOURCE`.
- **`modules.tsv`**: one row per file: name, size, MD5, systems and models that use it.
- **`asbuilt_vehicles.tsv`**: what each as-built-only vehicle row is (below).

A release with `N_MODULES` 0 is known to GM but its software is not in the database.

For `na-*`, whose schema is keyed by part number and VIN characters, not by model name:
**`calibrations.tsv`** (one row per file, with controllers, model years and VIN prefixes),
**`supported_controllers.tsv`** and **`asbuilt_configurations.tsv`**.

`SOURCE` says how we know a release's car:

- `catalogue`: it can be picked in the dealer menu (`SPS_VEHICLE`).
- `as-built`: GM has **no menu entry**; `SPS_CONFIGURATION` points at vehicle rows that do not exist in
  `SPS_VEHICLE` in GM's own database. They are only reachable through the as-built tables, the record of
  what each car left the factory with. The system comes from there, the model from decoding the VIN prefix
  with GM's vehicle catalogue ([`../globaltis/vc-2011/`](../globaltis/vc-2011/)). Their `MODELS` read `as-built:<model>`.

## How complete this is (audited 2026-12-17)

The first export (2026-12-12) was checked against the databases. What it had was right: all 9,974
files and all exported tables are byte-identical to a fresh export. What was wrong:

1. **Only 2 of 7 databases were exported.** The others were on the same ISO and VM.
2. **As-built tables were dropped as irrelevant.** That left 2,827 (2010) and 3,761 (2011) releases in
   the index with no system and no model. All are now identified. They are Holden Commodore/Caprice family,
   Antara/Captiva, Corsa-D ESP, Movano and Vivaro. **None is for the Astra-H.**
3. **Tables not named `SPS_*` were skipped** (`TYPE4_STRING`, `XML_VCI`, `RPO_STRING`, …).
4. **The index cut model lists to six names** ("+9 more"), so searching it for Astra-H missed 21 phone-module
   releases, and 19 releases without a description row in `2010` were missing altogether.

The exporter now walks the system catalogue, so a table cannot be forgotten, and fails if any row count
differs. Every file is checked against GM's MD5 (or, for `na-*`, the gzip CRC).

Known flaws in the source itself: a few Chinese/Japanese/Korean labels hold `U+FFFD` or `?` where GM's
conversion lost characters.

### Left out of git

`vin/` holds the tables about individual cars: VIN serial numbers (`SPS_ASBUILT_VIN`, `_VINSERIAL`, `_VCI`,
`VCI_AsBuilt_String`) and **other owners' security codes** (`SPS_SECURITYCODE`). They are exported and kept
on this machine only (`.gitignore`). What the indexes need from them is stored without serial numbers in
`index/asbuilt_*.tsv`, so rebuilding an index without `vin/` gives the same result.

## Deeper queries

Join chain of the SPS schema (load the TSVs into SQLite for ad-hoc joins):

```
SPS_VEHICLE (VEHICLEID -> MODELCODE, MODELYEARCODE, SALESMAKECODE,
             CONTROLLERID [2010 databases] / FUNCTIONID -> SPS_FUNCTION -> CONTROLLERID [2011])
  -> SPS_CONFIGURATION (VEHICLEID -> ECUID)
       -> SPS_ECUDESCRIPTION (release and validity dates)
       -> SPS_ECUSOFTWARE    (IDENTTYPE/IDENTVALUE = part and software numbers)
       -> SPS_HARDWARE       (HWID -> SPS_HWDESCRIPTION: hardware it may be flashed to)
       -> SPS_MODULES        (MODULEID, MODULENAME, MODULEORDER)
            -> SPS_BLOBS     (size, MD5); file = blobs/<MODULEID>
SPS_ASBUILT_VCI (car -> VCI) -> SPS_ASBUILT_VEHICLE (VCI -> VEHICLEID) -> SPS_CONFIGURATION
```

North America: `Supported_Controllers`/as-built VCI -> `VCI_Origin_Members_String` -> `COP` (superseding part
numbers) -> `EIL` (end item -> calibrations) -> `Calibration_Files`.

This car's engine ECU is `O758301C.BIN` + `SA58300A.dr` (`2011`, ECUID 8672852), also in
[`../ecu/simtec75/sps/`](../ecu/simtec75/sps/). Its GID runs 8.0.0 (ECUID 8102314) and its CIM hardware
`13250221` takes `M:10.62` (ECUID 8061913).

## Redoing the export

Sources: `GT32IO_B.iso` (2011 databases, zipped under `Windows/Disk1/InstData/CustomData/db/sps/`),
`Win XP Pro PE SP3.vmdk` (2010 databases, `Program Files/GlobalTIS/db/`) and the TIS2000 install in the OP-COM
VM (`SPSNAODB`). The Transbase 6 server runs under Wine in the `gtiswine` container, set up in
`../../TIS2000/.scratch/gtis/` (`tb6-setup.sh`); attach a CD database with `tbadm32.exe -Cf <name> h=… r=…`.

1. [`export/TbExport.java`](export/TbExport.java) dumps one database. The North American ones need
   `-Dfile.encoding=ISO-8859-1 -Dtb.charset=ISO-8859-1`.
   **Do not read blobs from the TIS2000 server over JDBC:** its old driver silently corrupts large ones. Use the
   server-side spool (`../../TIS2000/tools/spool.sh`).
2. [`export/organize.py`](export/organize.py) checks everything and writes `manifests/`, `blobs/` and `vin/`.
3. [`build_index.py`](build_index.py) writes `index/`.
