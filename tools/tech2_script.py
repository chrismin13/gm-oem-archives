#!/usr/bin/env python3
"""Disassemble the Tech2 diagnostic scripts (``scrcode0..20.ext``), with strings filled in.

The scripts hold the programming logic of every Opel control unit (which DID, byte and bit an option
goes to). Tech2 ships its own disassembler for them: a 68k routine in ``t3apps2.dwn`` (file offset
``0x19662``..``0x1AA38``). This tool runs that routine in Unicorn, so the mnemonics are Tech2's own.

Needs the Python package ``unicorn``. Formats and the instruction summary: ``tech2/README.md``.

    python3 -m tools.tech2_script dis 2087 207e         # full listing
    python3 -m tools.tech2_script dis --compact 209f    # one line per basic block, RD[xx]/WR[xx] = buffer byte
    python3 -m tools.tech2_script find "Variant Config" # functions that reference a string
"""
from __future__ import annotations

import argparse
import re
import struct
from typing import Dict, Iterator, List, Tuple

from tools.tech2_db import Tech2DB

BASE = 0x12A0000                 # load address of t3apps2.dwn (its internal calls are absolute)
DIS_START, DIS_END = BASE + 0x19662, BASE + 0x1AA38
SPRINTF, STRCPY, MEMSET = 0xD5C4, 0xD962, 0xCFEE   # opsys.dwn helpers, replaced in Python
CODE, OUT, STATE, STACK = 0x300000, 0x320000, 0x320200, 0x3E0000


class ScriptDisassembler:
    def __init__(self, db: Tech2DB):
        from unicorn import UC_ARCH_M68K, UC_HOOK_CODE, UC_MODE_BIG_ENDIAN, Uc
        from unicorn import m68k_const as mc

        self.db, self.mc = db, mc
        index = db.read_file("scrindex.ext")
        self.pool = db.read_file("scrcode.ind")
        self.entries: List[Tuple[int, int]] = [
            struct.unpack(">IH", index[i:i + 6]) for i in range(0, len(index) - 5, 6)
        ]
        order = sorted((n, o, i) for i, (o, n) in enumerate(self.entries) if n <= 20 and i > 1)
        self.end: Dict[int, int] = {}
        for a, b in zip(order, order[1:] + [(99, 0, 0)]):
            self.end[a[2]] = b[1] if b[0] == a[0] else len(db.read_file(f"scrcode{a[0]}.ext"))

        self.mu = mu = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
        mu.ctl_set_cpu_model(mc.UC_CPU_M68K_M68020)
        mu.mem_map(0, 0x400000)
        mu.mem_map(0x1200000, 0x200000)
        mu.mem_write(BASE, db.read_file("t3apps2.dwn"))
        mu.mem_write(0, b"\x4e\x75" * 0x10000)      # RTS everywhere in the opsys range
        mu.hook_add(UC_HOOK_CODE, self._opsys, begin=0, end=0x1FFFF)

    # --- opsys calls made by the routine ---
    def _cstr(self, addr: int) -> bytes:
        out = b""
        while True:
            chunk = bytes(self.mu.mem_read(addr, 64))
            if 0 in chunk:
                return out + chunk[:chunk.index(0)]
            out, addr = out + chunk, addr + 64

    def _opsys(self, mu, addr, _size, _ud) -> None:
        sp = mu.reg_read(self.mc.UC_M68K_REG_A7)

        def arg(off, n=4):
            return int.from_bytes(mu.mem_read(sp + off, n), "big")

        if addr == SPRINTF:
            off = 12

            def field(m):
                nonlocal off
                spec = m.group(0)
                if spec[-1] == "s":
                    text, off = self._cstr(arg(off)).decode("latin1"), off + 4
                    return text
                n = 4 if "l" in spec else 2
                val, off = arg(off, n), off + n
                return spec.replace("l", "") % val

            text = re.sub(r"%[0-9]*l?[Xxds]", field, self._cstr(arg(8)).decode("latin1")).encode("latin1")
            mu.mem_write(arg(4), text + b"\0")
            mu.reg_write(self.mc.UC_M68K_REG_D0, len(text))
        elif addr == STRCPY:
            mu.mem_write(arg(4), self._cstr(arg(8)) + b"\0")
        elif addr == MEMSET:
            mu.mem_write(arg(4), bytes([arg(8, 2) & 0xFF]) * arg(10, 2))
        else:
            raise RuntimeError(f"unexpected opsys call 0x{addr:x}")

    # --- public API ---
    def code(self, func: int) -> bytes:
        if func not in self.end:
            raise SystemExit(f"no script function 0x{func:04x}")
        off, n = self.entries[func]
        return self.db.read_file(f"scrcode{n}.ext")[off:self.end[func]]

    def constant(self, i: int) -> int | None:
        return struct.unpack(">I", self.pool[i * 4:i * 4 + 4])[0] if i * 4 + 4 <= len(self.pool) else None

    def label(self, i: int) -> str:
        v = self.constant(i)
        if v is None:
            return ""
        text = repr(self.db.get_string(v)) if 0 < v <= self.db.string_count else ""
        return f"{v:08x} {text}".strip()

    def dis(self, func: int) -> Iterator[Tuple[int, bytes, str, str]]:
        """Yield ``(offset, bytes, text, comment)``."""
        code, pos, state, in_pool = self.code(func), 0, b"\0" * 8, False
        mu, mc = self.mu, self.mc
        while pos < len(code):
            prev = state
            mu.mem_write(CODE, code[pos:pos + 16].ljust(16, b"\0"))
            mu.mem_write(OUT, b"\0" * 128)
            mu.mem_write(STATE, state)
            mu.mem_write(STACK, struct.pack(">IHIIIII", 0, pos & 0xFFFF, CODE, OUT, STATE, STATE + 2, STATE + 4))
            mu.reg_write(mc.UC_M68K_REG_A7, STACK)
            mu.emu_start(DIS_START, DIS_END, count=200000)
            size = mu.reg_read(mc.UC_M68K_REG_D0) & 0xFFFF
            line = self._cstr(OUT).decode("latin1")
            state = bytes(mu.mem_read(STATE, 8))
            raw = code[pos:pos + size]
            text = line[line.index(":") + 1:].strip() if ":" in line else line
            first, _, rest = text.partition(" ")
            if raw and first.upper() == raw.hex().upper()[:len(first)]:
                text = rest.strip()
            comment = ""
            if "(data)" in text:              # repeat of the last MOVE/PUSH (BLOCKxy)
                if in_pool and len(raw) >= 2:
                    comment = self.label(int.from_bytes(raw[:2], "big"))
                text = "." + raw.hex()
            elif len(raw) >= 4 and raw[1] & 0xF == 8 and raw[0] >> 4 in (8, 9, 0xA, 0xB):
                comment, in_pool = self.label(int.from_bytes(raw[2:4], "big")), True
            elif not text.startswith("BLOCK"):
                in_pool = False
            yield pos, raw, re.sub(r"\s+", " ", text), comment
            if "??" in line:
                size = size or 2
            elif size == 0 and struct.unpack(">h", prev[:2])[0] >= 0:
                size = 2
            pos += size

    def compact(self, func: int) -> str:
        """Join a listing into basic blocks; shorten the usual ``buffer[struct.offset + n]`` access."""
        out = []
        for pos, raw, text, comment in self.dis(func):
            m = re.match(r"(B\w+|GOTO) ([+-])([0-9A-F]{4})", text)
            if m:
                delta = int(m.group(3), 16) * (1 if m.group(2) == "+" else -1)
                text, comment = f"{m.group(1)} ->{pos + delta}", ""
            text = text.replace("CHKXS.L", "CX").replace("CHKXD.L", "CXD")
            if text:
                out.append(f"@{pos} {text}" + (f" <{comment}>" if comment else ""))
        s = " | ".join(out)
        head = (r"@(\d+) MOVEXS\.L 04 \| @\d+ CX \S+ \| @\d+ PUSH\.L \S+ \| @\d+ ADD\.L (\w+) \| ")
        s = re.sub(head + r"@\d+ POPXS\.L \| @\d+ CX \S+ \| @\d+ PUSH\.B \S+", r"@\1 RD[\2]", s)
        s = re.sub(head + r"@\d+ POPXD\.L \| @\d+ PUSH\.B (\S+) \| @\d+ CXD \S+ \| @\d+ POP\.B \S+", r"@\1 WR[\2]=\3", s)
        return re.sub(r"(\| @\d+ (?:RETVAL|WR|B\w+ ->|GOTO)[^|]*)", r"\1\n", s)

    def find(self, query: str) -> Iterator[Tuple[int, str]]:
        """Functions whose code contains a constant-pool index of a matching string (may give false hits)."""
        q = query.lower()
        n = self.db.string_count
        wanted = {}
        for i in range(len(self.pool) // 4):
            v = self.constant(i)
            if v and v <= n and q in (s := self.db.get_string(v)).lower():
                wanted[i] = s
        if not wanted:
            return
        pat = re.compile(b"|".join(re.escape(struct.pack(">H", i)) for i in wanted))
        for func in sorted(self.end):
            hits = {wanted[int.from_bytes(m.group(0), "big")] for m in pat.finditer(self.code(func))}
            if hits:
                yield func, "; ".join(sorted(hits))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--blobs", help="Tech2 blobs directory (default: 121.000)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("dis", help="disassemble functions (hex ids)")
    p.add_argument("func", nargs="+", type=lambda s: int(s, 16))
    p.add_argument("--compact", action="store_true")
    p = sub.add_parser("find", help="functions that reference a string")
    p.add_argument("text")
    args = ap.parse_args()
    d = ScriptDisassembler(Tech2DB(args.blobs) if args.blobs else Tech2DB())
    if args.cmd == "find":
        for func, hits in d.find(args.text):
            print(f"{func:04x} file{d.entries[func][1]}  {hits[:200]}")
        return
    for f in args.func:
        print(f"\nFUNC {f:04x} scrcode{d.entries[f][1]}.ext @0x{d.entries[f][0]:x}")
        if args.compact:
            print(d.compact(f))
        else:
            for pos, raw, text, comment in d.dis(f):
                print(f"{pos:5d} {raw.hex():14s} {text}{'   ; ' + comment if comment else ''}")


if __name__ == "__main__":
    main()
