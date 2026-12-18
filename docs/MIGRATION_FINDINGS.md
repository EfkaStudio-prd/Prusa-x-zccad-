# LAPORAN DEEP-DIVE MIGRASI ZCCAD -> PRUSASLICER (2026-12-18)

Metode: audit bukti (T.gcode, Advertisingfix/ListSampingfix.gcode, fix.ini,
KITAKITAFIX_RE.ini, PHYSICAL_RUN.md, T25RC GCODE_SETTINGS) + pengujian langsung
PrusaSlicer 2.9.8 CLI (probe STL overhang, config dump `--save`, satu knob per uji).
Target: PrusaSlicer jadi slicer resmi Iguana 800; hasil STL rapi & dalam envelope
melt terbukti mesin.

## Envelope fisik (jangkar semua keputusan)

- E/mm dinding terbukti: **0.134286** (formula bead vendor: 1.2^3 / (2.401042 x 1.75^3)) -
  identik di T.gcode, Advertisingfix, ListSampingfix, KITAKITAFIX_RE.
- Melt terbukti: dinding F3000 (50 mm/s) x 0.323 mm3/mm = **16.15 mm3/s** = batas atas.
- Fisik nyata (PHYSICAL_RUN.md): cetakan sukses 2-tool; T25RC: retract 3.0 mm valid.

## Temuan desync (ZCCAD vs PrusaSlicer) - semua terverifikasi empiris

| # | Desync | Bukti | Perbaikan di preset |
|---|---|---|---|
| 1 | Model flow: vendor = bead konstan (bebas layer); Prusa = lebar x layer (rounded-rect spacing = w - h(1-pi/4)) | probe: dinding 0.1271 tanpa koreksi | extrusion_multiplier = 0.948073 -> dinding 0.134286 PERSIS |
| 2 | Bridge flow Prusa = pi/4 x w^2 (Flow.mm3_per_mm, source) -> support di atas udara 0.34-0.47 E/mm = 2.5-3.5x dinding; vendor TIDAK PUNYA konsep bridge (shell huruf tidak pernah menutup di atas udara) | probe Z>=1.15: 0.3409; spacing 2.5/1.2/0.6 = flow sama (no-op); width 0.42 -> flow turun | support/interface/bridge speed 18/18/14 mm/s -> semua <= 16.1 mm3/s |
| 3 | `support_material_spacing` TIDAK mengatur flow support (hanya lebar yang mengatur) | uji A/B spacing | (diketahui; flow dikendalikan lewat #2) |
| 4 | Prusa auto-emit suhu sendiri M104/M140 | config `autoemit_temperature_commands=0` | suhu 220/220 via start gcode vendor |
| 5 | Prusa satu-extruder menolak T1/T2 purge vendor ("invalid toolchange" di GCodeProcessor - warning, bukan error firmware; PHYSICAL_RUN buktikan T0/T1/T2 valid di mesin) | log CLI | dibiarkan (dialek vendor); warning tidak memengaruhi gcode |
| 6 | Fan Prusa = persen (0-100), vendor = 0-255 | error validasi `bridge_fan_speed` | 100 |
| 7 | Prusa default first_layer 0.35; vendor 0.3 flat | semua INI terbukti dbHeightLayer=0.3 | first_layer_height = 0.3 |
| 8 | solid_infill_extrusion_width auto = 1.35 (bukan 1.2) | header gcode Prusa "solid infill 1.35mm" | pin 1.2 |
| 9 | E-mode: vendor G82 absolut + G92 E0 hanya purge; Prusa M82 + G92 E0 tiap loop (kadang 2x beruntun) | out_s_prusa: 299 reset | converter v3: s_abs + e_offset (E monotonik) |
| 10 | Travel default 130; vendor F18000/F12000 (fix.ini) | feed census gcode | travel_speed 300 |
| 11 | Skirt: vendor preside 2 loop @15mm; Prusa default 0 | FRAME INFINITY dbOffsetPreSide=15 iNumPreSide=2 | skirts=2, skirt_distance=15 |
| 12 | Retract: vendor 0 mid-body; T25RC tervalidasi 3.0 mm | GCODE_SETTINGS.md | retract_length 3, retract_before_travel 5 |
| 13 | Nozzle 0.4 default Prusa; mesin 1.2 | profil mesin | nozzle_diameter 1.2 |

## Preset final (terpasang %APPDATA%\PrusaSlicer)

- Printer `Iguana 800 ZCCAD`: bed 800x800x65, nozzle 1.2, start/end gcode vendor penuh
  (G82, purge 85mm, park 750,750, cooldown 30C), retract 3.
- Filament `Iguana PLA ZCCAD`: 1.75, 220/220, multiplier 0.948073, max vol 16 mm3/s, fan 100%.
- Print `0.30mm ZCCAD Native`: layer 0.3, 3 dinding @1.2, gyroid 15%, top/bottom monotonic 4,
  gap-fill off, seam aligned+scarf, classic generator, overhangs off, dinding 50 / first 21 /
  travel 300 / support 18 / interface 18 / bridge 14, brim 3, skirts 2@15.

## Verifikasi final SIGN_S_test_prusa_ZCCAD.gcode

- Dinding = 0.134286 (identik karakter T.gcode); support/interface dalam envelope.
- Worst-case melt 16.1 mm3/s vs batas 16.15 -> PASS (probe semua TYPE).
- Dialek utuh: G82 sekali di header, purge & footer verbatim, T2 zona, E monotonik, 0 retract di tengah ekstrusi.
- 101 layer Z 0.3..24.0, 68 g, 1h08m.
- NOT_RUN: cetak fisik (operator).

## Sisa terbuka untuk Dwi

1. Suhu: sampel template 220 C; T25RC tervalidasi 230 C - pakai 220 (ikuti template),
   naikkan ke 230 kalau first layer kurang nempel (bukti T25RC mendukung 230).
2. T2 pada cetakan 1 warna: persis perilaku vendor (zona glue 3), tapi makna fisik slot 3
   = transparan (PHYSICAL_RUN). Kalau ekstrusi tidak jalan, converter `--tool T0`.
3. Scarf seam: aktif; kalau firmware vendor tersendat di gerakan Z mikro, set
   seam_slope_type kembali none.
