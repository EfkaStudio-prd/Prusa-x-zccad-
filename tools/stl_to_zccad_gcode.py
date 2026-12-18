#!/usr/bin/env python3
"""Convert OrcaSlicer/PrusaSlicer G-code into the ZCCAD (LitCAD) dialect.

Usage: python3 stl_to_zccad_gcode.py ORCA.gcode OUT.gcode [--tool T2]

Region handling (evidence: ZCCAD-BREAKDOWN docs/03 + captured T.gcode):
- HEADER (up to and incl. `M117 Printing...` of the vendor start block):
  pass through verbatim except junk M-codes and M82/M83 (G82 in the header
  already declares absolute E). The vendor purge block (G92 E0 + E-85/E85)
  must keep its exact absolute values - never rebase it.
- BODY (after M117, until `;G code end`):
  - E rewritten as vendor-style monotonic absolute (G82). Slicer relative-E
    (M83) and per-loop `G92 E0` resets are folded into a running offset.
  - junk slicer M-codes stripped (M73 progress, M201/M203/M204/M205 limits,
    M140 bed, M900 PA, M486 objects).
  - vendor colour-zone tool inserted right after M117 (default T2, per the
    captured T.gcode where FRAME INFINITY maps every zone to glue 3).
- FOOTER (`;G code end` ... end): pass through verbatim (park X750 Y750,
  G91 relative retract, cooldown).

Self-checks must pass before the output file is written.
"""
import argparse
import re
import sys
from pathlib import Path

DROP = re.compile(r'^\s*(M73|M140|M201|M203|M204|M205|M900|M486|M1002|M59|M60|M61)\b')
MOVE = re.compile(r'^(G[01])\b(.*)$')

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('in_gcode')
    ap.add_argument('out_gcode')
    ap.add_argument('--tool', default='T2', choices=['T0', 'T1', 'T2'])
    a = ap.parse_args()

    src = Path(a.in_gcode).read_text(errors='ignore').splitlines()
    out: list[str] = []
    mode = 'header'
    e_abs = 0.0        # last output-space E value written
    s_abs = 0.0        # slicer-space absolute E (its own origin)
    e_offset = 0.0     # accumulated slicer-origin shifts from G92 E0 folds
    relative = False
    stats = {'retracts': 0, 'extrusions': 0, 'z_max': 0.0, 'dropped': 0,
             'g92_body': 0}
    unexpected: list[str] = []

    for raw in src:
        s = raw.strip()

        # ---- footer: verbatim -------------------------------------------------
        if mode == 'footer' or s.startswith(';G code end'):
            mode = 'footer'
            out.append(raw)
            continue

        # ---- comments: keep everywhere ---------------------------------------
        if not s or s.startswith(';'):
            out.append(raw)
            continue

        # ---- header: verbatim values, strip junk ------------------------------
        if mode == 'header':
            if s.startswith('M82'):
                stats['dropped'] += 1
                continue
            if s.startswith('M83'):
                print('FAIL: relative-E marker in vendor header region', file=sys.stderr)
                return 1
            if DROP.match(s):
                stats['dropped'] += 1
                continue
            out.append(raw)
            if s.startswith('M117'):
                mode = 'body'
                out.append('; body converted to ZCCAD dialect: monotonic absolute E (G82), '
                           'vendor tool, slicer-only M-codes stripped')
                out.append(f'{a.tool} ; vendor colour-zone tool '
                           '(FRAME INFINITY: all zones glue 3 -> T2)')
            continue

        # ---- body --------------------------------------------------------------
        if s.startswith('M82'):
            relative = False
            stats['dropped'] += 1
            continue
        if s.startswith('M83'):
            relative = True
            stats['dropped'] += 1
            continue
        if DROP.match(s):
            stats['dropped'] += 1
            continue
        if re.match(r'^G92\b', s):
            m2 = re.search(r'\bE(-?[\d.]+)', s)
            if m2 and float(m2.group(1)) == 0.0 and not relative:
                # slicer origin resets to zero: shift the offset by the slicer-space
                # remainder. Safe even for two consecutive G92 E0 lines.
                e_offset += s_abs
                s_abs = 0.0
                stats['g92_body'] += 1
                stats['dropped'] += 1
                continue
            unexpected.append(s)
            continue
        if re.match(r'^G[23]\b', s):
            print(f'FAIL: arc move present: {s!r}', file=sys.stderr)
            return 1
        m = MOVE.match(s)
        if m:
            cmd, rest = m.group(1), m.group(2)
            words = re.findall(r'([XYZEF])(-?[\d.]+)', rest)
            ez = next((float(v) for k, v in words if k == 'E'), None)
            if ez is not None:
                if relative:
                    de = ez
                    s_abs += ez
                else:
                    s_abs = ez
                    de = (s_abs + e_offset) - e_abs
                target = s_abs + e_offset
                e_abs = target
                if de < -1e-9:
                    stats['retracts'] += 1
                elif de > 1e-9:
                    stats['extrusions'] += 1
                out.append(f'{cmd} ' + ' '.join(
                    (f'E{target:.5f}' if k == 'E' else f'{k}{v}') for k, v in words))
            else:
                out.append(raw)
            fz = next((float(v) for k, v in words if k == 'Z'), None)
            if fz is not None:
                stats['z_max'] = max(stats['z_max'], fz)
            continue
        if s.startswith(('T0', 'T1', 'T2')):
            out.append(raw)
            continue
        if s.startswith(('M104', 'M106', 'M107', 'M109', 'M117', 'M84', 'G4', 'G82',
                         'G21', 'G28', 'G90', 'G91')):
            out.append(raw)
            continue
        unexpected.append(s)
        out.append(raw)

    if unexpected:
        print('FAIL: lines outside the vendor command set:', file=sys.stderr)
        for u in unexpected[:10]:
            print(f'  {u!r}', file=sys.stderr)
        return 1

    text = '\n'.join(out) + '\n'

    # ---- self-checks -----------------------------------------------------------
    body = text.split('M117', 1)[1].split(';G code end', 1)[0]
    assert 'M83' not in body and '\nM82' not in body, 'relative-E marker survived in body'
    assert len(re.findall(r'^\s*G82\b', text, re.M)) == 1, 'G82 must appear exactly once (header)'
    assert stats['z_max'] <= 65, 'Z above printable height'
    assert not re.search(r'^T[3-6]\b', body, re.M), 'unexpected tool index in body'
    # monotonic-ish E in body: only small negative dips allowed (wipe), if any
    es = [float(m) for m in re.findall(r'^G1 .*?\bE(-?\d*\.?\d+)', body, re.M)]
    assert max(es) < 1e6, f'E value overflow: {max(es)}'
    dips = [b - a for a, b in zip(es, es[1:]) if b < a - 1e-6]
    assert all(d > -6.0 for d in dips), f'body E dip exceeds 6 mm: {min(dips) if dips else 0}'
    for i, l in enumerate(out):
        st = l.strip()
        if st.startswith(('G0 ', 'G1 ')):
            m = re.search(r'\bZ(-?[\d.]+)', st)
            if m:
                assert float(m.group(1)) >= -0.01, f'negative Z at line {i}: {st!r}'
    Path(a.out_gcode).write_text(text)
    print(f"OK {a.out_gcode}: extrusions {stats['extrusions']}, retracts {stats['retracts']}, "
          f"Z max {stats['z_max']:.2f}, G92 folded {stats['g92_body']}, "
          f"dropped {stats['dropped']}, tool {a.tool}")
    return 0

if __name__ == '__main__':
    sys.exit(main())
