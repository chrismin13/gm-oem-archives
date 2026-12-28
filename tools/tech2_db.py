#!/usr/bin/env python3
"""Reader & CLI for the archived Opel/Vauxhall Tech2 v121.000 PCMCIA card image.

Reads directly from ``tech2/121.000/blobs/`` (gzipped files exported from
GlobalTIS ``t2w_sdt2io``). Provides programmatic and CLI access to:

- String table (``strhdren.ext`` + ``strngsen.ext`` with ``0x03`` dictionary expansion)
- Code File archive (``compr_cf.sqz`` ``0xBB`` LZ77 banks ``cfc001..cfc006.prg``,
  ``cffd.prg``, ``cfcl.prg``, ``cfddi.prg``, ``cfg001.prg``)
- Script bytecode index & constant pool (``scrindex.ext``, ``scrcode*.ext``, ``scrcode.ind``)

Examples:
    python3 -m tools.tech2_db self-test
    python3 -m tools.tech2_db strings "Windscreen"
    python3 -m tools.tech2_db cf-list --filter-size 1333
    python3 -m tools.tech2_db cf-dump 8 5
    python3 -m tools.tech2_db cf-diff 50:4 8:5
"""
from __future__ import annotations

import argparse
import gzip
import os
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BLOBS_DIR = REPO_ROOT / "tech2" / "121.000" / "blobs"


@dataclass(frozen=True)
class DidSlice:
    did: int
    offset: int
    size: int


@dataclass(frozen=True)
class CfDescriptor:
    fid: int
    mode: int
    total_len: int
    dids: Tuple[DidSlice, ...]
    raw: bytes


@dataclass(frozen=True)
class CfEntry:
    cls: int
    index: int
    version: int
    fid: int
    bank: int
    offset: int
    size: int


def parse_ext_sections(data: bytes) -> List[Tuple[int, int, int, bytes]]:
    """Parse a Tech2 ``.ext`` multi-section container: ``[u32 nsec]`` + ``nsec * [u32 off, u16 esz, u32 cnt]``."""
    nsec = struct.unpack(">I", data[0:4])[0]
    secs = []
    for i in range(nsec):
        off, esz, cnt = struct.unpack(">IHI", data[4 + i * 10 : 14 + i * 10])
        secs.append((off, esz, cnt, data[off : off + esz * cnt]))
    return secs


def decompress_bb_lz77(blob: bytes) -> bytes:
    """Decompress a Tech2 ``compr_cf.sqz`` bank (``0xBB`` escape LZ77).

    ``0xBB 0xBB`` emits literal ``0xBB``; ``0xBB <u8 len> <u16_be dist>`` copies
    ``len`` bytes from ``len(out) - dist``.
    """
    out = bytearray()
    i = 0
    n = len(blob)
    while i < n:
        b = blob[i]
        if b == 0xBB:
            if blob[i + 1] == 0xBB:
                out.append(0xBB)
                i += 2
            else:
                ln = blob[i + 1]
                dist = (blob[i + 2] << 8) | blob[i + 3]
                start = len(out) - dist
                for k in range(ln):
                    out.append(out[start + k])
                i += 4
        else:
            out.append(b)
            i += 1
    return bytes(out)


def parse_cfg_descriptor(fid: int, raw: bytes) -> CfDescriptor:
    """Parse a ``cfg001.prg`` DID-table programming descriptor (when mode == 0x03)."""
    if len(raw) < 9:
        return CfDescriptor(fid=fid, mode=-1, total_len=0, dids=(), raw=raw)
    mode = raw[6]
    dids: List[DidSlice] = []
    if mode == 0x03:
        n_dids = raw[8]
        pos = 9
        for _ in range(n_dids):
            if pos + 7 > len(raw):
                break
            did = raw[pos]
            off = struct.unpack(">I", raw[pos + 1 : pos + 5])[0]
            sz = struct.unpack(">H", raw[pos + 5 : pos + 7])[0]
            dids.append(DidSlice(did=did, offset=off, size=sz))
            pos += 7
    total = sum(d.size for d in dids)
    return CfDescriptor(fid=fid, mode=mode, total_len=total, dids=tuple(dids), raw=raw)


class Tech2DB:
    """Lazy reader over a gzipped Tech2 card directory (``tech2/121.000/blobs/``)."""

    def __init__(self, blobs_dir: Path | str = DEFAULT_BLOBS_DIR):
        self.blobs_dir = Path(blobs_dir)
        self._cache: Dict[str, bytes] = {}
        self._strings_loaded = False
        self._cf_loaded = False

    def read_file(self, name: str) -> bytes:
        key = name.lower()
        if key not in self._cache:
            path = self.blobs_dir / key
            self._cache[key] = gzip.decompress(path.read_bytes())
        return self._cache[key]

    # --- Strings (strhdren.ext + strngsen.ext) ---

    def _load_strings(self) -> None:
        if self._strings_loaded:
            return
        sh = parse_ext_sections(self.read_file("strhdren.ext"))
        self._strs = self.read_file("strngsen.ext")
        self._s_bases = struct.unpack(f">{sh[0][2]}I", sh[0][3])
        self._s_rels = struct.unpack(f">{sh[1][2]}H", sh[1][3])
        self._d_bases = struct.unpack(f">{sh[2][2]}I", sh[2][3])
        self._d_rels = struct.unpack(f">{sh[3][2]}H", sh[3][3])
        self._d_blob = sh[4][3]
        self._strings_loaded = True

    def _expand_str(self, buf: bytes, off: int, depth: int = 0) -> str:
        if depth > 8:
            return ""
        out: List[str] = []
        i = off
        n = len(buf)
        while i < n and buf[i] != 0:
            b = buf[i]
            if b == 3:
                tid = (buf[i + 1] << 8) | buf[i + 2]
                doff = self._d_bases[tid >> 8] + self._d_rels[tid]
                out.append(self._expand_str(self._d_blob, doff, depth + 1))
                i += 3
            elif b < 0x20:
                out.append(f"\\x{b:02x}")
                i += 1
            else:
                out.append(chr(b))
                i += 1
        return "".join(out)

    @property
    def string_count(self) -> int:
        self._load_strings()
        return len(self._s_rels)

    def get_string(self, sid: int) -> str:
        """Return 1-based Tech2 string ID ``sid``."""
        self._load_strings()
        if sid <= 0 or sid > len(self._s_rels):
            return f"<SID 0x{sid:04x}>"
        idx = sid - 1
        off = self._s_bases[idx // 250] + self._s_rels[idx]
        return self._expand_str(self._strs, off)

    # --- Code Files (compr_cf.sqz + cffd.prg + cfcl.prg + cfddi.prg + cfg001.prg) ---

    def _load_cf(self) -> None:
        if self._cf_loaded:
            return
        sqz = self.read_file("compr_cf.sqz")
        hdr_len = struct.unpack(">H", sqz[1:3])[0]
        parts = [
            p.strip()
            for p in sqz[6 : 6 + hdr_len].decode("ascii").strip("\x00\r\n ,").split(",")
            if p.strip()
        ]
        banks_meta = [(parts[i], int(parts[i + 1]), int(parts[i + 2])) for i in range(0, len(parts), 3)]
        data_start = len(sqz) - (banks_meta[-1][1] + banks_meta[-1][2])
        self._banks: Dict[int, bytes] = {
            idx: decompress_bb_lz77(sqz[data_start + off : data_start + off + sz])
            for idx, (_name, off, sz) in enumerate(banks_meta, 1)
        }
        self._banks[0x81] = self.read_file("cfg001.prg")

        cffd = self.read_file("cffd.prg")
        self._fmap: Dict[int, Tuple[int, int, int, int]] = {}
        for off in range(10, len(cffd), 10):
            fid, foff, fsz, bank, flag = struct.unpack(">HIHBB", cffd[off : off + 10])
            self._fmap[fid] = (bank, foff, fsz, flag)

        cfcl = self.read_file("cfcl.prg")
        self._classes: Dict[int, List[CfEntry]] = {}
        self._class_cfg_fid: Dict[int, int] = {}
        for off in range(0, len(cfcl), 8):
            ver, idx, fid, cls = struct.unpack(">HHHH", cfcl[off : off + 8])
            if ver == 0xFFFF and idx == 0xFFFF:
                self._class_cfg_fid[cls] = fid
            else:
                bank, foff, fsz, _flag = self._fmap[fid]
                self._classes.setdefault(cls, []).append(
                    CfEntry(cls=cls, index=idx, version=ver, fid=fid, bank=bank, offset=foff, size=fsz)
                )

        # Parse cfddi.prg: one length-prefixed record per class (in order of cfcl class numbers)
        cfddi = self.read_file("cfddi.prg")
        self._ddi_by_class: Dict[int, List[Tuple[int, List[int]]]] = {}
        pos = 0
        cls_id = 0
        while pos + 2 <= len(cfddi):
            rlen = struct.unpack(">H", cfddi[pos : pos + 2])[0]
            pos += 2
            dr = cfddi[pos : pos + rlen]
            pos += rlen
            groups: List[Tuple[int, List[int]]] = []
            if dr:
                ng = dr[0]
                p = 1
                for _ in range(ng):
                    cnt, ddi = struct.unpack(">HH", dr[p : p + 4])
                    p += 4
                    idxs = list(struct.unpack(f">{cnt}H", dr[p : p + 2 * cnt]))
                    p += 2 * cnt
                    groups.append((ddi, idxs))
            self._ddi_by_class[cls_id] = groups
            cls_id += 1

        self._cf_loaded = True

    def list_classes(self) -> List[int]:
        self._load_cf()
        return sorted(set(self._classes) | set(self._class_cfg_fid))

    def get_class_entries(self, cls: int) -> List[CfEntry]:
        self._load_cf()
        return list(self._classes.get(cls, []))

    def get_class_ddis(self, cls: int) -> List[Tuple[int, List[int]]]:
        self._load_cf()
        return list(self._ddi_by_class.get(cls, []))

    def get_class_descriptor(self, cls: int) -> Optional[CfDescriptor]:
        self._load_cf()
        fid = self._class_cfg_fid.get(cls)
        if fid is None or fid not in self._fmap:  # some classes point at fid 0 (no descriptor)
            return None
        return parse_cfg_descriptor(fid, self.read_fid(fid))

    def read_fid(self, fid: int) -> bytes:
        self._load_cf()
        bank, foff, fsz, _flag = self._fmap[fid]
        return self._banks[bank][foff : foff + fsz]

    def get_cf_entry(self, cls: int, index: int, version: Optional[int] = None) -> CfEntry:
        entries = [
            e
            for e in self.get_class_entries(cls)
            if e.index == index and (version is None or e.version == version)
        ]
        if not entries:
            raise KeyError(f"Code File not found: cls={cls} index={index:03d} version={version}")
        return entries[-1]

    def get_cf_payload(self, cls: int, index: int, version: Optional[int] = None) -> Tuple[CfEntry, bytes]:
        entry = self.get_cf_entry(cls, index, version)
        return entry, self.read_fid(entry.fid)

    def get_cf_dids(self, cls: int, index: int, version: Optional[int] = None) -> Tuple[CfEntry, Dict[int, bytes]]:
        """Extract a mode-0x03 Code File split into ``{did: bytes}`` according to its ``cfg001.prg`` table."""
        entry, raw = self.get_cf_payload(cls, index, version)
        desc = self.get_class_descriptor(cls)
        if desc is None or not desc.dids:
            raise ValueError(f"Class {cls} does not have a mode-0x03 DID descriptor")
        # Mode-0x03 payloads are wrapped as [u16_be payload_len][payload][00 00]
        body = raw[2 : 2 + desc.total_len]
        if struct.unpack(">H", raw[0:2])[0] != desc.total_len:
            raise ValueError(f"Unexpected length prefix in cls={cls} idx={index:03d}")
        return entry, {d.did: body[d.offset : d.offset + d.size] for d in desc.dids}


def _cmd_self_test(db: Tech2DB, _args: argparse.Namespace) -> None:
    assert db.get_string(0xC137) == "ECC (Electronic Climate Control)"
    assert db.get_string(0xA1FB) == "Program Code Index"
    classes = db.list_classes()
    print(f"Strings: {db.string_count:,} | Code File classes: {len(classes)}")

    # Verify Opera Audio Index 021 04 bit-exact against repo eeprom dump if present
    opera_ref = REPO_ROOT / "eeprom" / "audio_index_02104.bin"
    if opera_ref.exists():
        ref = opera_ref.read_bytes()
        matches = []
        for cls in classes:
            for e in db.get_class_entries(cls):
                if e.index == 21 and e.version == 4 and e.size == len(ref) + 4:
                    raw = db.read_fid(e.fid)
                    if struct.unpack(">H", raw[0:2])[0] == len(ref) and raw[2 : 2 + len(ref)] == ref:
                        matches.append((cls, e.fid))
        assert matches, "Failed to match eeprom/audio_index_02104.bin in compr_cf.sqz"
        print(f"Verified Opera audio_index_02104.bin ({len(ref)}B) bit-exact in cls={matches[0][0]} fid={matches[0][1]}")

    # Verify Astra-H (cls 8) and Zafira-B (cls 50) ECC payloads
    for cls, expected in [(8, [(5, 1), (6, 1), (7, 2), (8, 2)]), (50, [(3, 1), (4, 1)])]:
        desc = db.get_class_descriptor(cls)
        assert desc is not None and desc.mode == 0x03 and len(desc.dids) == 13 and desc.total_len == 1329
        got = [(e.index, e.version) for e in db.get_class_entries(cls)]
        assert got == expected, f"cls {cls}: expected {expected}, got {got}"
        for idx, ver in expected:
            _e, dids = db.get_cf_dids(cls, idx, ver)
            assert dids[0x40][:5].decode("ascii") == f"{idx:03d}{ver:02d}"
            assert dids[0x4F] == b"\x5a"
    print("Verified all 6 Astra-H (cls 8) and Zafira-B (cls 50) ECC Code Index payloads (13 DIDs, 1329B each).")


def _cmd_strings(db: Tech2DB, args: argparse.Namespace) -> None:
    q = args.query.lower()
    shown = 0
    for sid in range(1, db.string_count + 1):
        s = db.get_string(sid)
        if q in s.lower():
            print(f"0x{sid:04x}: {s}")
            shown += 1
            if shown >= args.limit:
                break


def _cmd_cf_list(db: Tech2DB, args: argparse.Namespace) -> None:
    for cls in db.list_classes():
        entries = db.get_class_entries(cls)
        if not entries:
            continue
        sizes = sorted({e.size for e in entries})
        if args.filter_size is not None and args.filter_size not in sizes:
            continue
        desc = db.get_class_descriptor(cls)
        ddis = db.get_class_ddis(cls)
        ddi_str = ", ".join(f"0x{d:04x}:[{','.join(f'{i:03d}' for i in idxs)}]" for d, idxs in ddis)
        did_str = (
            f"mode=0x{desc.mode:02x} {len(desc.dids)} DIDs ({desc.total_len}B)"
            if desc and desc.dids
            else f"mode=0x{desc.mode:02x}" if desc else "no-cfg"
        )
        idx_str = " ".join(f"{e.index:03d}v{e.version:02d}" for e in entries[:8])
        if len(entries) > 8:
            idx_str += f" ... ({len(entries)})"
        print(f"cls {cls:3d} | sz={sizes} | {did_str:24s} | {idx_str} | DDI: {ddi_str}")


def _cmd_cf_dump(db: Tech2DB, args: argparse.Namespace) -> None:
    desc = db.get_class_descriptor(args.cls)
    if desc and desc.dids:
        entry, dids = db.get_cf_dids(args.cls, args.index, args.version)
        print(f"cls={entry.cls} index={entry.index:03d} ver={entry.version:02d} fid={entry.fid} ({entry.size}B)")
        for d in desc.dids:
            chunk = dids[d.did]
            if all(b == 0xFF for b in chunk):
                print(f"  DID 0x{d.did:02X} ({d.size:3d}B): <all 0xFF>")
            else:
                last = len(chunk)
                while last > 0 and chunk[last - 1] == 0xFF:
                    last -= 1
                print(f"  DID 0x{d.did:02X} ({last:3d}/{d.size:3d}B): {chunk[:last].hex(' ')}")
    else:
        entry, raw = db.get_cf_payload(args.cls, args.index, args.version)
        print(f"cls={entry.cls} index={entry.index:03d} ver={entry.version:02d} fid={entry.fid} ({len(raw)}B)")
        for off in range(0, len(raw), 16):
            print(f"  {off:04x}: {raw[off:off+16].hex(' ')}")


def _parse_spec(spec: str) -> Tuple[int, int, Optional[int]]:
    parts = spec.split(":")
    if len(parts) == 2:
        return int(parts[0]), int(parts[1]), None
    if len(parts) == 3:
        return int(parts[0]), int(parts[1]), int(parts[2])
    raise argparse.ArgumentTypeError("Expected cls:idx or cls:idx:ver (e.g. 50:4 or 8:5)")


def _cmd_cf_diff(db: Tech2DB, args: argparse.Namespace) -> None:
    c1, i1, v1 = _parse_spec(args.a)
    c2, i2, v2 = _parse_spec(args.b)
    e1, d1 = db.get_cf_dids(c1, i1, v1)
    e2, d2 = db.get_cf_dids(c2, i2, v2)
    print(f"Diff cls {e1.cls} {e1.index:03d}v{e1.version:02d} -> cls {e2.cls} {e2.index:03d}v{e2.version:02d}:")
    total = 0
    for did in sorted(set(d1) | set(d2)):
        b1, b2 = d1[did], d2[did]
        for off, (x, y) in enumerate(zip(b1, b2)):
            if x != y:
                total += 1
                print(f"  DID 0x{did:02X} +0x{off:02x}: 0x{x:02x} -> 0x{y:02x}")
    print(f"Total differing bytes: {total}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--blobs", default=str(DEFAULT_BLOBS_DIR), help="Path to gzipped Tech2 blobs directory")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("self-test", help="Verify string decoding, Opera audio index, and ECC Code Indexes")

    p = sub.add_parser("strings", help="Search Tech2 English string table")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=40)

    p = sub.add_parser("cf-list", help="List Code File classes")
    p.add_argument("--filter-size", type=int, help="Only show classes with payloads of this byte size")

    p = sub.add_parser("cf-dump", help="Dump a Code File by class and index")
    p.add_argument("cls", type=int)
    p.add_argument("index", type=int)
    p.add_argument("--version", type=int)

    p = sub.add_parser("cf-diff", help="Diff two DID-based Code Files (format: cls:idx or cls:idx:ver)")
    p.add_argument("a")
    p.add_argument("b")

    args = ap.parse_args()
    db = Tech2DB(args.blobs)
    {
        "self-test": _cmd_self_test,
        "strings": _cmd_strings,
        "cf-list": _cmd_cf_list,
        "cf-dump": _cmd_cf_dump,
        "cf-diff": _cmd_cf_diff,
    }[args.cmd](db, args)


if __name__ == "__main__":
    main()
