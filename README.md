# Prusa-x-ZCCAD — Iguana 800 slicing bridge

Migrasi penuh parameter cetak ZCCAD (`3D Print Software S528` / LitCAD) ke
**PrusaSlicer 2.9.8**, agar PrusaSlicer menjadi slicer resmi printer huruf
Iguana 800. Dibangun dari bukti, bukan port buta: formula bead hasil
dekompilasi (`ZCCAD-BREAKDOWN`), pasangan INI/G-code teruji, physical run
(`Letter-Labs`), dan pengujian empiris langsung pada PrusaSlicer CLI.

## Status (2026-12-18)

| Item | Status |
|---|---|
| Dinding E/mm = 0.134286 (identik vendor) | PASS — terverifikasi slice nyata |
| Semua jenis ekstrusi ≤ 16.15 mm3/s (envelope melt terbukti) | PASS (probe semua TYPE) |
| Dialek ZCCAD utuh (G82, purge T0/T1, park 750,750, T2) | PASS — self-check converter |
| Cetak fisik | **NOT_RUN — menunggu uji operator** (file S Base siap) |

## Isi

- `presets/` — ketiga preset terpasang (printer `Iguana 800 ZCCAD`, filament
  `Iguana PLA ZCCAD`, print `0.30mm ZCCAD Native`). Salin ke
  `%APPDATA%\PrusaSlicer\{printer,filament,print}\`.
- `tools/` — converter `stl_to_zccad_gcode.py` (PrusaSlicer/Orca → dialek
  ZCCAD: E absolut monotonik, header/footer vendor verbatim, scarf seam
  dijaga), `normalize_stl.py`, batch slice CLI.
- `docs/MIGRATION_FINDINGS.md` — laporan deep-dive: 13 temuan desync
  ZCCAD↔PrusaSlicer + bukti empiris masing-masing.
- `docs/JOB_README.md` — log job SIGN (STL → slice → konversi).
- `examples/SIGN_S_Base_ZCCAD.gcode` — file uji cetak huruf S Base
  (45 g, 47 mnt) siap langsung ke mesin.

## Cara pakai

1. Salin preset ke `%APPDATA%\PrusaSlicer\`, restart PrusaSlicer.
2. Import STL → pilih ketiga preset ZCCAD → Slice.
3. `python3 tools/stl_to_zccad_gcode.py <output-prusa>.gcode <out>.gcode`
4. Cetak file hasil konversi. Uji pertama selalu satu huruf kecil.

Batas: riset interop atas perangkat milik sendiri. Tidak membypass proteksi
vendor; G-code vendor dipakai sebagai acuan dialek untuk perangkat yang sama.
