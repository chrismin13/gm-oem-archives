# Tech2 and Tech1 software archive

Every Tech2 and Tech1 software version in the GlobalTIS software-download databases, 17 in all, with all
languages. [`versions.tsv`](versions.tsv) lists them with dates and source databases.

| Folder | What |
|---|---|
| `10.700/` | Opel/Vauxhall Tech2 for the old 10 MB card (2001) |
| `119.000/`, `120.000/`, **`121.000/`** | Opel/Vauxhall Tech2, July–September 2010. `121.000` is the one reverse engineered below |
| `135.002/`, `136.000/`, **`137.000/`** | Opel/Vauxhall Tech2, October–December 2011 (newest) |
| `gt-hhr-30.001/` … `30.004/` | Opel GT and Chevrolet HHR |
| `saab-esp-1.000/` | Opel/Vauxhall and Saab special for DTC C0131 08 (ESP) |
| `tech1/` | Tech1: Opel 1987–97, APV 93–95, Isuzu 87–99, North America 17.002/17.003. GM's database has no files for 15 of the language entries of `opel-87-97` (listed in `versions.tsv`); the TIS2000 copy lacks them too |
| `cards/` | 32/10 MB card images that come with Tech2Win (gzipped). `Opel_current` is closest to `121.000` by content, but not a file-by-file match |
| `tech2win/` | Tech2Win's CANdi and Tech2 boot firmware. The Tech2Win installers are in [`../globaltis/downloads/`](../globaltis/downloads/) |

While [`sps/`](../sps/) holds ECU flash software, the Tech2 card holds **every Code Index binary payload** (376 ECU classes in `121.000` across Astra-H, Zafira-B, Vectra-C, Corsa-C/D, Meriva, Tigra-B, etc.), all **Variant Configuration scripts**, **KWP2000/GMLAN scenario tables**, **DID/DPID/CPID maps**, **UI strings**, and **help documents**.

## Layout

```
<version>/
  blobs/        language-neutral + English files, gzip exactly as in the database
  lang/<XX>/    the other languages (same file names where Tech2 uses the same name)
  manifest.tsv  every file: sizes, SHA-256 of the raw bytes, language, card location
```

Made by [`organize.py`](organize.py) from [`../sps/export/TbExport.java`](../sps/export/TbExport.java) output; every
file is checked against the MD5 in the database.

## Reverse-Engineered File Formats

All formats below are implemented and verified in [`tools/tech2_db.py`](../tools/tech2_db.py):

- **`.ext` multi-section container** (`strhdren.ext`, `ecu.ext`, `vinproc.ext`, `datadisp.ext`, `cpid.ext`, `epid.ext`, `scenlst1.ext`, `scenmsg.ext`, …):
  `[u32_be nsec]` followed by `nsec` 10-byte descriptors `[u32_be offset][u16_be elem_size][u32_be count]`.
- **String table (`strhdren.ext` + `strngsen.ext`)**:
  1-based string IDs (`idx = sid - 1`; 64,197 strings). Offset is `s_bases[idx // 250] + s_rels[idx]` (sections 0–1 of `strhdren.ext`). Byte `0x03 <u16_be tid>` recursively expands dictionary token `d_bases[tid >> 8] + d_rels[tid]` from section 4 (`d_blob`).
- **Code File archive (`compr_cf.sqz`, `cffd.prg`, `cfcl.prg`, `cfddi.prg`, `cfg001.prg`)**:
  - `compr_cf.sqz`: 6-byte header (`01 <u16_be hdr_len> 00 00 00`) + single-line ASCII CSV of 6 banks (`cfc001.prg..cfc006.prg`, offset, compressed size). Each bank uses `0xBB`-escape LZ77 (`0xBB 0xBB` → literal `0xBB`; `0xBB <u8 len> <u16_be dist>` → copy `len` bytes from `len(out) - dist`). Verified 100% bit-exact against `eeprom/audio_index_02104.bin` (171/171 bytes in `cls 11`, `fid 189`).
  - `cffd.prg`: 10-byte header + 5,102 10-byte records `[u16 fid][u32 offset][u16 size][u8 bank][u8 flag]`, where `bank 1..6` = `cfc001..cfc006.prg` and `bank 0x81` = `cfg001.prg`.
  - `cfcl.prg`: 5,104 8-byte records `[u16 ver][u16 idx][u16 fid][u16 cls]`. Sentinel `ver=0xFFFF, idx=0xFFFF` gives the class's `cfg001.prg` programming descriptor `fid`.
  - `cfddi.prg`: 376 length-prefixed records mapping each class's ECU DDI (`DID 0x9A`) to allowed Code Index numbers.
  - `cfg001.prg`: programming descriptors (e.g. `mode = 0x03` gives the exact ordered list of `(did, offset, size)` written by KWP2000 `0x3B`).
- **Diagnostic scripts (`scrindex.ext`, `scrcode0..20.ext`, `scrcode.ind`)**:
  `scrindex.ext` holds 6-byte entries `[u32 offset][u16 file_no]` indexed by function ID; `scrcode.ind` is the 32-bit big-endian constant pool loaded by bytecode `98 08 <u16 idx>`.
  [`tools/tech2_script.py`](../tools/tech2_script.py) disassembles them with Tech2's own routine (`t3apps2.dwn`, load base `0x12A0000`, file offset `0x19662`..`0x1AA38`) run in Unicorn; over all functions of 121.000 it leaves 195 unknown opcodes. Stack machine: low nibble of the operand byte = source mode, high nibble = destination mode, mode 8 = constant pool. `BLOCKxy n` repeats the next `MOVE`/`PUSH` n more times (x source, y destination: V given, I up, D down, S same). `(FP-14)+X` is a caller's buffer. Common helpers: `0081` read bits, `007E` write bits, `0083`/`0080` read/write an option table, `012A` read/write a DID list, `00A3` option names, `02D3` code index programming, `00DA` Car Pass.
- **GMLAN/KWP2000 scenarios (`scens.dwn`)**:
  68000 (`m68k`, loaded at `0x04200000`) scenario engine (`canscen.c`) plus per-ECU 14-byte scenario instruction lists and the `0x8000..0x801B` GMLAN service table at `0x2EABC` (`0x8000=0x04`, `0x8001=0xAE`, `0x8010=0x1A`, `0x8015=0x23`, `0x8017=0x20`, `0x8018=0x27`, `0x801B=0x3B`).

## Usage (`tools/tech2_db.py`)

```sh
python3 -m tools.tech2_db self-test            # verify strings, Opera 021 04, and all 6 ECC Code Indexes
python3 -m tools.tech2_db strings "Windscreen" # search all 64,197 English Tech2 strings
python3 -m tools.tech2_db cf-list --filter-size 1333
python3 -m tools.tech2_db cf-dump 8 5          # dump Astra-H LHD ECC Code Index 005 01 by DID
python3 -m tools.tech2_db cf-diff 50:4 8:5     # byte-by-byte diff Zafira-B 004 01 -> Astra-H 005 01
```

```sh
python3 -m tools.tech2_script dis --compact 209f   # e.g. the cluster's service interval bytes (needs `unicorn`)
python3 -m tools.tech2_script find "Trailer Hitch"  # functions that use a string
```
