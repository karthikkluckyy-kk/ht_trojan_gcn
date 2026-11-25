#!/usr/bin/env python3
"""Make Verilog simulation models from a Liberty (.lib) file: usage  python3 lib2v.py cells.lib cells.v
Handles combinational cells (function strings) and flip-flops (ff group, async clear/preset). Latches, clock gates and
tri-state cells are skipped (the synthesized AES netlist does not use them). Standard library only."""
import re, sys

def blocks(txt, head):
    """yield (name, body) for every  'head (name) { ... }'  with brace matching"""
    for m in re.finditer(r'\b' + head + r'\s*\(\s*"?([^")]+?)"?\s*(?:,\s*"?([^")]+?)"?\s*)?\)\s*\{', txt):
        i, d = m.end(), 1
        while d and i < len(txt):
            d += (txt[i] == '{') - (txt[i] == '}')
            i += 1
        yield m.group(1), m.group(2), txt[m.end():i - 1]

def expr(s):
    s = s.replace('*', '&').replace('+', '|').replace('!', '~')
    return s

def main(lib, out):
    txt = re.sub(r'/\*.*?\*/', '', open(lib).read(), flags=re.S)
    txt = txt.replace('\\\n', ' ')
    o, n, skipped = [], 0, []
    for cname, _, body in blocks(txt, 'cell'):
        if re.search(r'\b(latch|statetable)\s*\(', body) or 'three_state' in body:
            skipped.append(cname); continue
        pins = []
        for pname, _, pb in blocks(body, 'pin'):
            d = re.search(r'direction\s*:\s*"?(\w+)', pb)
            f = re.search(r'function\s*:\s*"([^"]*)"', pb)
            pins.append((pname, d.group(1) if d else 'input', f.group(1) if f else None))
        ff = next(blocks(body, 'ff'), None)
        ports = [p for p, _, _ in pins]
        decl = [f'  {"output" if d == "output" else "input"} {p};' for p, d, _ in pins]
        lines = [f'module {cname} ({", ".join(ports)});'] + decl
        if ff:
            iq, iqn, fb = ff
            nx = re.search(r'next_state\s*:\s*"([^"]*)"', fb).group(1)
            ck = re.search(r'clocked_on\s*:\s*"([^"]*)"', fb).group(1)
            cl = re.search(r'\bclear\s*:\s*"([^"]*)"', fb)
            pr = re.search(r'\bpreset\s*:\s*"([^"]*)"', fb)
            lines += [f'  reg {iq};', f'  wire {iqn} = ~{iq};']
            sens, body_ = [f'posedge {expr(ck)}' if not ck.startswith('!') else f'negedge {ck[1:]}'], ''
            if cl:
                lines.append(f'  wire _clr = {expr(cl.group(1))};'); sens.append('posedge _clr'); body_ += f'if (_clr) {iq} <= 1\'b0; else '
            if pr:
                lines.append(f'  wire _pre = {expr(pr.group(1))};'); sens.append('posedge _pre'); body_ += f'if (_pre) {iq} <= 1\'b1; else '
            lines.append(f'  always @({" or ".join(sens)}) {body_}{iq} <= {expr(nx)};')
        for p, d, f in pins:
            if d == 'output' and f is not None:
                lines.append(f'  assign {p} = {expr(f)};')
        lines.append('endmodule')
        o.append('\n'.join(lines)); n += 1
    open(out, 'w').write('`timescale 1ns/1ps\n' + '\n\n'.join(o) + '\n')
    print(f'{n} cells written to {out}; skipped (latch/tri-state/clock-gate): {len(skipped)}')

if len(sys.argv) != 3:
    sys.exit(__doc__)
main(*sys.argv[1:])
