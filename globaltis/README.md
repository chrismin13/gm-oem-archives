# Other GlobalTIS databases

The databases around [`../sps/`](../sps/) (ECU software) and [`../tech2/`](../tech2/) (Tech2 software), from the
same GlobalTIS installs. Laid out by [`organize.py`](organize.py); each folder has `manifests/` (all tables),
`files/` (files stored in them) and `export_report.tsv` (row counts checked against the database).

| Folder | Contents |
|---|---|
| [`downloads/`](downloads/) | GM's tool-download store (`cdl`, 2010 and 2011): GDS and **GDS2** installers and diagnostic data for all makes, **MDI** interface software, **Tech2Win** 1.101–1.602, J2534 drivers, **Pontiac Vibe** reflash packages, Landi Renzo LPG software, labour-time data. 168 files, all matching GM's checksums; list in [`downloads/index.tsv`](downloads/index.tsv). Files GM stored compressed end in `.gz`. |
| `sc-2010/`, `sc-2011/` | Programming instructions shown during SPS sessions (all languages), vehicle navigation tables, the SPS client's native libraries |
| `vc-2010/`, `vc-2011/`, `vcr-2011/` | GM's vehicle catalogue: VIN structure and VIN-to-model decoding, used by `sps/build_index.py` |
| `rpo-2010/`, `rpo-2011/` | Option-code (RPO) descriptions |
| `svfb-2011/`, `swdl-languages/` | Survey forms, language list |

`vin/` folders are not in git: the option lists of 5.7 million individual cars (`RPO_VIN`) and the dealer
hardware-key registry. This car's VIN is not in either year's list.

**Not archived:** the service information (`si`), labour-time (`lt`), help and news databases, and the server's own
empty or administrative ones (`acl`, `dls`, `dtclog`, `hwkreplacement`, `lg`, `msg`, `storage`, `syslog`). They remain on
`GT32IO_B.iso`.

The service information is the December 2011 successor of what `../TIS2000` already holds (2010 release). Compared by
document number on 2026-12-17: for the **Astra-H** only 16 of 4,167 English documents are new and all 3,578 circuit
diagrams are already in TIS2000. New overall are about 40,000 English entries (many only figures), mostly Astra-J,
Meriva-B, Zafira-C, Insignia, Antara, Ampera and Movano-B, plus 146 field remedies. TIS2000 in turn has about 40,600
documents, mostly for older cars, that GlobalTIS lacks. Contents of documents with the same number were not compared.
