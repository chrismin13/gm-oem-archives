# gm-oem-archives

Archival extraction and indexing tools for **GM / Opel / Vauxhall GlobalTIS SPS**, **Tech2 / Tech2Win**, and **GlobalTIS** OEM databases (excluding all per-car `*/vin/` tables).

## Contents

| Path | Size | Purpose |
|---|---:|---|
| [`sps/`](sps/README.md) | 1.84 GB | 7 GlobalTIS SPS databases (`2010`, `2011`, `da-2011`, `ga-2010`, `ga-2011`, `na-2008`, `na-2009`), manifests, indexes, and gzipped firmware blobs |
| [`tech2/`](tech2/README.md) | 193 MB | Extracted Tech2 / Tech2Win card databases (`10.700`–`137.000`, `gt-hhr`, `saab-esp`, `tech1`) |
| [`globaltis/`](globaltis/README.md) | 1.38 GB | Organized GlobalTIS software, SPS client, language, and metadata snapshots |
| [`tools/sps.py`](tools/sps.py) | — | Query & extract SPS releases/blobs (`python3 -m tools.sps models|show|find|extract|verify`) |
| [`tools/tech2_db.py`](tools/tech2_db.py) | — | Query Tech2 card strings, Code Files, and ECC/module payloads (`python3 -m tools.tech2_db self-test`) |
| [`tools/tech2_script.py`](tools/tech2_script.py) | — | Disassemble & trace Tech2 VM scripts (`python3 -m tools.tech2_script dis|find`) |

## Related Repositories & Mirrors

| Project | Description | Links |
|---|---|---|
| **opcom-linux** | Zero-dep Linux OP-COM USB V2 driver, ISO-TP/KWP, `KeepAwake`, capture decoders | [GitHub](https://github.com/chrismin13/opcom-linux) · [Tangled](https://tangled.org/chrismin13.com/opcom-linux) |
| **opel-astra-h-re** | Opel Astra-H GID/CID Delta (V850 RE, custom BC, Doom, emulator, flasher) & CIM (`M:10.62` HCS12 RE) | [GitHub](https://github.com/chrismin13/opel-astra-h-re) · [Tangled](https://tangled.org/chrismin13.com/opel-astra-h-re) |
| **siemens-c16x-re** | Siemens VDO C166/C167 engine ECU RE (Opel Simtec 75 + Ford SIM29 1.6 Ti-VCT), XDF, calibrations, flasher | [GitHub](https://github.com/chrismin13/siemens-c16x-re) · [Tangled](https://tangled.org/chrismin13.com/siemens-c16x-re) |
| **TIS2000 Web** | Interactive Opel/Vauxhall TIS2000 wiring diagrams, field remedies, REST API & MCP | [tis2000.chrismin13.com](https://tis2000.chrismin13.com) · [Tangled](https://tangled.org/chrismin13.com/tis2000) |
| **OpelEPC Web** | Interactive Opel EPC 4 parts catalog, REST API & MCP | [opelepc.chrismin13.com](https://opelepc.chrismin13.com) · [Tangled](https://tangled.org/chrismin13.com/opelepc) |
