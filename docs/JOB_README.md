# SIGN letter sign - job G-code (ZCCAD dialect)

Dibuat 2026-12-18. STL → OrcaSlicer CLI (profil Iguana terverifikasi) → post-processor
dialek ZCCAD. Target: printer huruf Iguana 800 (bed 800×800×65, nozzle 1.2, PLA 220°C).

## File

| File | Isi | Filamen | Estimasi waktu |
|---|---|---|---|
| (v1 dihapus — digantikan smooth) |
| `SIGN_cover_smooth_ZCCAD.gcode` | Cover saja (24 mm) | 241 g | 3 j 52 m |
| `SIGN_base_smooth_ZCCAD.gcode` | Base saja (25 mm) | 192 g | 2 j 33 m |

## Pipeline (ulang untuk STL lain)

1. `python3 normalize_stl.py` — taruh STL di atas bed (Z0), hindari overlap.
2. `cmd.exe /c slice.bat` — slice via Orca CLI dengan profil ter-install:
   machine `Iguana 800 - 1.2 Nozzle`, filament `Iguana PLA @Iguana`,
   process `0.40mm General 3D @Iguana` (layer 0.4, line 1.2, gyroid 15%, 4 shell atas/bawah).
   Keluaran mentah: `out_*/plate_1.gcode`.
3. `python3 stl_to_zccad_gcode.py out_<x>/plate_1.gcode SIGN_<x>_ZCCAD.gcode`
   — konversi ke dialek ZCCAD: E absolut (G82), buang M73/M140/M201/M203/M204/M205/M900,
   pilih tool zona warna vendor (default `T2`, sesuai sampel vendor; `--tool T0` untuk override).
   Self-check jalan sebelum file ditulis.

## Bukti dialect (vs `template gcode/T.gcode` vendor)

- Header purge T0/T1 + retract/prime ±85 mm @F1200/F1500: identik.
- Footer park `X750 Y750` + retract E-85 + M84 + cooldown M104 S30: identik.
- `G82` E absolut satu kali di header; body tanpa M82/M83.
- Suhu 220/220 + 30: identik. Travel F10800 (vendor 18000 - lebih pelan, aman).
- E/mm dinding shell: 0.1343 (terverifikasi di docs/12). Untuk blok solid, E/mm infill/
  top surface mengikuti model lebar-jalur Orca (flow ratio 0.948 kalibrasi vendor) —
  memang berbeda dari formula bead shell vendor.

## Deviasi yang disengaja / status

- `T2` dipakai untuk body (persis sampel vendor FRAME INFINITY: semua zona glue 3 → T2).
  Makna fisik T2 vs T0 pada mesin = UNKNOWN (indeks zona lem, bukan nozzle ketiga).
  Kalau ekstrusi tidak jalan, coba varian `--tool T0`.
- Blok manuver "extruder switch" vendor setelah purge tidak direproduksi (langsung cetak).
- Ada 3 retract kecil di body (vendor tidak pernah retract mid-body).
- Tinggi akhir: Base +0.15 mm (25.15), Cover −0.05 mm (23.95) — pembulatan layer Orca.
- Orca menata ulang posisi objek di plat (otomatis, tetap on-bed tanpa overlap).
- NOT_RUN: uji cetak fisik, penerimaan firmware terhadap file ini, cek GUI Orca.

## Update 2026-12-18 (v2 smooth wall)

Proses ganti ke preset baru **`0.40mm Smooth Wall @Iguana`** (ter-install di Orca,
muncul di GUI setelah restart). Perubahan khalus dinding, bukti = perilaku wall T.gcode:

| Opsi | Nilai | Alasan (bukti vendor) |
|---|---|---|
| `wall_loops` | 3 | iThichnessCount=3 (FRAME INFINITY) |
| `outer_wall_speed`/`inner_wall_speed`/`small_perimeter_speed` | 50 mm/s | dinding vendor konstan F3000 |
| `seam_slope_type` | external (scarf seam) | sambungan loop nyaris tak terlihat |
| `precise_outer_wall` | 1 | lebar bead luar konstan 1.2 mm |
| `filter_out_gap_fill` | 1 | vendor tidak punya gap-fill |
| `infill_wall_overlap` | 10% | infill tidak mendorong dinding luar |
| `enable_overhang_speed` | 0 | kecepatan konstan |
| `top_surface_pattern`/`bottom_surface_pattern` | monotonicline | permukaan atas/bawah searah |

Catatan v2: scarf seam menambah gerakan Z mikro di sambungan (analiser membaca
ribuan "layer" — normal); firmware vendor terbukti menerima Z mid-print (T.gcode).
Support tetap ada (geometri STL punya overhang internal yang tidak dimiliki shell DXF vendor).
Slice ulang: edit `slice.bat` (sudah menunjuk preset Smooth Wall) → `cmd.exe /c slice.bat`
→ `python3 stl_to_zccad_gcode.py out_<x>/plate_1.gcode SIGN_<x>_smooth_ZCCAD.gcode`.

## Update 2026-12-18 (v3): setup PrusaSlicer

PrusaSlicer 2.9.8 terbuka di desktop -> port penuh profil terverifikasi ke preset baru
(di `%APPDATA%\PrusaSlicer\`, muncul di GUI setelah restart, preset lama tidak disentuh):

| Preset | Isi |
|---|---|
| Printer `Iguana 800 ZCCAD` | bed 800x800x65, nozzle 1.2, `autoemit_temperature_commands=0` (semua suhu lewat start gcode vendor), retract 0 (vendor tanpa retract mid-body), start gcode: header ZCCAD penuh (M104/M109 220, G21 G90 **G82** G28, purge T0/T1 85mm, M117) - end gcode: footer vendor (park X750 Y750, G91 E-85, M84, M104 S30) |
| Filament `Iguana PLA ZCCAD` | PLA 1.75, 220/220, extrusion_multiplier 0.948073 (E/mm ~0.134), max volumetric 20, fan 100% |
| Print `0.40mm Smooth Wall ZCCAD` | layer 0.4, 3 perimeter @1.2, gyroid 15%, top/bottom monotonic 4 lapis, infill overlap 10%, gap fill off, seam aligned + scarf (`seam_slope_type=external`, diterima Prusa 2.9.8), overhang speed off, dinding 50 mm/s, first layer 21 (F1260), travel 180 |

Perbedaan parser PrusaSlicer yang ditangani converter (`stl_to_zccad_gcode.py` v3):
- PrusaSlicer menulis `G92 E0 ; reset extrusion distance` tiap loop + kadang dua kali
  beruntun -> offset E di-rebase sehingga body tetap monotonik absolut seperti vendor
  (header purge & footer dilewati verbatim, tidak di-rebase).
- M82 di-drop (G82 di header sudah mendeklarasikan absolut).
- Regex nilai E mendukung format `E.37683` (tanpa nol depan).

File uji: `SIGN_S_test_prusa_ZCCAD.gcode` (S dari STL asli, 78.6 g, 1j03m) - E monotonik,
0 retract, suhu 220/220, footer park X750 Y750 - verifikasi vs T.gcode PASS.

## Update 2026-12-18 (v4): preset vendor-native murni (bukan port Orca)

Latar: hasil cetak dengan preset port-Orca hancur. Analisis angka menunjukkan penyebab
terkuat (INFERRED): dinding dicetak di 26.8 mm3/s = 1.66x kemampuan melt terbukti mesin
(16.15 mm3/s dari dinding F3000 vendor) -> kekurangan lelehan -> cetakan rusak.

Preset ditulis ulang murni dari bukti vendor (T.gcode + FRAME INFINITY/fix.ini + formula
bead hasil dekompilasi docs/03):

| Parameter | Nilai | Sumber bukti |
|---|---|---|
| extrusion_multiplier | 0.948073 | diturunkan: E/mm 0.134286 x luas filament / (spacing 1.1356 x layer 0.3); spacing = width - height x (1 - pi/4) - model aliran PrusaSlicer classic. KONVERGEN ke angka yang sama |
| perimeter_generator | classic | Arachne memodulasi lebar aliran - vendor tidak |
| overhangs | 0 | vendor tidak punya kompensasi overhang (aliran dinding overhang 3.1x vendor dinonaktifkan) |
| max_volumetric_speed | 16 mm3/s | batas melt terbukti: 0.323 mm3/mm x 50 mm/s = 16.15 |
| layer_height / first_layer_height | 0.3 / 0.3 | semua sampel terbukti vendor (0.4 hanya dari profil Orca) |
| perimeter/external/small speed | 50 | F3000 vendor |
| first_layer_speed | 21 | F1260 vendor |
| travel_speed | 300 | F18000 vendor |
| support speed | 30 / interface 21 | kelas footstep/preside vendor (F1800/F1260) |
| brim_width | 3 | preventCurl dbCurlWidth = 3 |

Hasil verifikasi S test (SIGN_S_test_prusa_ZCCAD.gcode):
- E/mm External perimeter / Perimeter / Brim = **0.134286** (identik T.gcode)
- dinding <= 15.2 mm3/s (di bawah batas melt terbukti 16.15)
- E monotonik tanpa reset, 0 retract, suhu 220/220, footer park X750 Y750
- 72 g, 1j31m (layer 0.3)
