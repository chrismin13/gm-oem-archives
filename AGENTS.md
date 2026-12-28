# AGENTS.md — gm-oem-archives

OEM archive repository for GM/Opel GlobalTIS SPS (`sps/`), Tech2 (`tech2/`), and GlobalTIS (`globaltis/`), plus their Python query/disassembly tools (`tools/{sps,tech2_db,tech2_script}.py`).

## Rules

- **Never commit `sps/*/vin/` or `globaltis/*/vin/`** (gitignored — contain third-party vehicle VINs and security codes).
- **Sibling symlinks:** `../EHUConnect` and `../opel-astra-h-re` symlink into `sps/`, `tech2/`, `globaltis/`, and `tools/{sps,tech2_db,tech2_script}.py`. Keep directory layout and CLI signatures backward-compatible.
