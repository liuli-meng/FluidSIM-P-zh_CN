# -*- coding: utf-8 -*-
"""Apply the optimized Microsoft YaHei component-library typography.

Run after patch_pe_resources.py / fix_rsrc_vsize.py (idempotent).

Runtime tracing showed that the visible component-library captions and group
headings are created by the generic font builder at VA 0x4A9F80.  Its
non-Russian Arial fallback is the single reference at file offset 0x0AA164.
The other three original Arial references (0x04B622, 0x091C86, 0x091CD4)
affect other/default UI fonts and stay untouched to avoid global side effects.

Simply substituting the family made YaHei render at its tiny regular bitmap
(about 8 px Chinese advance), so strokes looked crowded.  A small executable
trampoline in .text slack now adjusts only two requests from that builder:

  * regular caption request (height 12, weight 400) -> weight 700.  GDI picks
    the real YaHei Bold face; its advance is still 8 px, so labels do not lose
    any extra characters but gain much clearer strokes.
  * bold group-heading request (height 14, weight 700) -> height 16.  Headings
    become legible while still fitting the existing header bars.
  * every other request, the Russian branch (global==7), and custom face
    requests pass through unchanged.  On systems without YaHei, GDI falls back
    to the original Arial appearance.
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.normpath(os.path.join(HERE, "..", "Pneumatic软件", "Pneumatic", "bin", "fl_sim_p.exe"))
BASE = 0x400000
FACE = b"Microsoft YaHei\x00"
OLD_VA = 0x5C7280

# File offsets == RVAs in this executable's first sections.
LIBRARY_FALLBACK_OFF = 0x0AA164       # builder: mov eax, 0x5c7280 (Arial)
UNCHANGED_ARIAL_REFS = (0x04B622, 0x091C86, 0x091CD4)
BUILDER_ENTRY_OFF = 0x0A9F80
ORIGINAL_BUILDER_ENTRY = bytes.fromhex("a0e81b6800")  # mov al, byte ptr [0x681be8]
CODE_CAVE_OFF = 0x1A2C00              # zero padding at end of mapped .text page

# 32-bit x86 code.  At the original builder entry, [esp+4] is arg1,
# [esp+0xc] is the requested height, and [esp+0x14] is the style flags.
# The code mutates only two argument combinations, then executes the displaced
# original instruction and jumps back to 0x4A9F85.
#
# 005a2c00  cmp dword ptr [0x5c8fec], 7
# 005a2c07  je original
# 005a2c09  cmp dword ptr [esp + 8], 0       ; custom face override?
# 005a2c0e  jne original
# 005a2c10  cmp dword ptr [esp + 0xc], 12    ; caption regular?
# 005a2c15  jne check_header
# 005a2c17  cmp dword ptr [esp + 0x14], 1
# 005a2c1c  jne check_header
# 005a2c1e  or  dword ptr [esp + 0x14], 2    ; weight 400 -> 700
# 005a2c23  jmp original
# check_header:
# 005a2c25  cmp dword ptr [esp + 0xc], 14    ; heading bold?
# 005a2c2a  jne original
# 005a2c2c  cmp dword ptr [esp + 0x14], 2
# 005a2c31  jne original
# 005a2c33  mov dword ptr [esp + 0xc], 16    ; requested height 14 -> 16
# original:
# 005a2c3b  mov al, byte ptr [0x681be8]     ; displaced original instruction
# 005a2c40  jmp 0x4a9f85
TRAMPOLINE = bytes.fromhex(
    "833dec8f5c0007"          # cmp dword ptr [0x5c8fec], 7
    "7432"                    # je +0x32 -> original
    "837c240800"              # cmp dword ptr [esp+8], 0
    "752b"                    # jne original
    "837c240c0c"              # cmp dword ptr [esp+0xc], 12
    "750e"                    # jne check_header
    "837c241401"              # cmp dword ptr [esp+0x14], 1
    "7507"                    # jne check_header
    "834c241402"              # or dword ptr [esp+0x14], 2
    "eb16"                    # jmp original
    "837c240c0e"              # check_header: cmp dword ptr [esp+0xc], 14
    "750f"                    # jne original
    "837c241402"              # cmp dword ptr [esp+0x14], 2
    "7508"                    # jne original
    "c744240c10000000"        # mov dword ptr [esp+0xc], 16
    "a0e81b6800"              # original: mov al, byte ptr [0x681be8]
    "e94073f0ff"              # jmp back to 0x4a9f85
)
assert len(TRAMPOLINE) == 69


def sections(d):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    optsz = struct.unpack_from("<H", d, pe + 20)[0]
    magic = struct.unpack_from("<H", d, pe + 24)[0]
    dd = pe + 24 + (96 if magic == 0x10B else 112)
    res_rva, res_size = struct.unpack_from("<II", d, dd + 16)
    secs = []
    st = pe + 24 + optsz
    for i in range(nsec):
        name = d[st + i * 40:st + i * 40 + 8].rstrip(b"\0").decode("latin1")
        vs, va, rs, ra = struct.unpack_from("<IIII", d, st + i * 40 + 8)
        secs.append(dict(name=name, va=va, vs=vs, ra=ra, rs=rs))
    return secs, res_rva, res_size


def resource_data_end(d, rsrc_rva, raw_off, raw_size):
    """Return max(end of data payload) relative to rsrc_rva."""
    best = 0

    def walk(rel):
        nonlocal best
        p = raw_off + rel
        n_named, n_id = struct.unpack_from("<HH", d, p + 12)
        for i in range(n_named + n_id):
            _name, off = struct.unpack_from("<II", d, p + 16 + i * 8)
            if off & 0x80000000:
                walk(off & 0x7FFFFFFF)
            else:
                drva, size, cp, res = struct.unpack_from("<IIII", d, raw_off + off)
                assert rsrc_rva <= drva < rsrc_rva + raw_size
                best = max(best, drva - rsrc_rva + size)
    walk(0)
    return best


def main():
    with open(EXE, "rb") as f:
        d = bytearray(f.read())
    secs, res_rva, res_size = sections(d)
    rsrc = next(s for s in secs if s["name"] == ".rsrc")
    text = next(s for s in secs if s["name"] == ".text")
    assert text["ra"] == text["va"] == 0x1000, "patch expects file offsets == RVAs for .text"
    assert text["ra"] <= CODE_CAVE_OFF and CODE_CAVE_OFF + len(TRAMPOLINE) <= text["ra"] + text["rs"]

    end = resource_data_end(d, res_rva, rsrc["ra"], rsrc["rs"])
    rel = (end + 3) & ~3
    va = BASE + res_rva + rel
    foff = rsrc["ra"] + rel
    old_q = struct.pack("<I", OLD_VA)
    new_q = struct.pack("<I", va)

    entry_rel = (CODE_CAVE_OFF - (BUILDER_ENTRY_OFF + 5)) & 0xFFFFFFFF
    entry_jump = b"\xE9" + struct.pack("<I", entry_rel)
    assert len(entry_jump) == len(ORIGINAL_BUILDER_ENTRY) == 5

    already = (
        d[BUILDER_ENTRY_OFF:BUILDER_ENTRY_OFF + 5] == entry_jump
        and d[LIBRARY_FALLBACK_OFF:LIBRARY_FALLBACK_OFF + 4] == new_q
        and d[CODE_CAVE_OFF:CODE_CAVE_OFF + len(TRAMPOLINE)] == TRAMPOLINE
    )
    if already:
        assert d[foff:foff + len(FACE)] == FACE, "font string missing"
        for o in UNCHANGED_ARIAL_REFS:
            assert d[o:o + 4] == old_q, "non-library Arial reference changed unexpectedly"
        print("already optimized: builder face at VA 0x%x, trampoline VA 0x%x" % (va, BASE + CODE_CAVE_OFF))
        return

    # Original, unoptimized image guards: one library fallback + three refs we
    # intentionally leave alone + original builder entry + empty code slack.
    assert d[BUILDER_ENTRY_OFF:BUILDER_ENTRY_OFF + 5] == ORIGINAL_BUILDER_ENTRY, "unexpected builder entry bytes"
    assert d[LIBRARY_FALLBACK_OFF:LIBRARY_FALLBACK_OFF + 4] == old_q, "unexpected library font reference"
    for o in UNCHANGED_ARIAL_REFS:
        assert d[o:o + 4] == old_q, "non-library Arial reference changed unexpectedly at 0x%x" % o
    assert rel + len(FACE) <= rsrc["rs"], "no space at .rsrc padding"
    assert all(b == 0 for b in d[foff:foff + len(FACE)]), ".rsrc font padding not empty"
    assert all(b == 0 for b in d[CODE_CAVE_OFF:CODE_CAVE_OFF + len(TRAMPOLINE)]), ".text code cave not empty"

    # 1. New face string in slack after the resource data (inside mapped .rsrc).
    d[foff:foff + len(FACE)] = FACE
    # 2. Repoint only the component-library builder fallback.
    d[LIBRARY_FALLBACK_OFF:LIBRARY_FALLBACK_OFF + 4] = new_q
    # 3. Install the two-family metric tuning trampoline and redirect entry.
    d[CODE_CAVE_OFF:CODE_CAVE_OFF + len(TRAMPOLINE)] = TRAMPOLINE
    d[BUILDER_ENTRY_OFF:BUILDER_ENTRY_OFF + 5] = entry_jump

    with open(EXE, "wb") as f:
        f.write(d)
    print("component-library font -> Microsoft YaHei, face VA 0x%x (file 0x%x), builder VA 0x%x -> cave VA 0x%x"
          % (va, foff, BASE + BUILDER_ENTRY_OFF, BASE + CODE_CAVE_OFF))
    print("metrics: caption h12 regular -> weight 700 (same 8 px advance); headings h14 bold -> h16; other requests unchanged")


if __name__ == "__main__":
    main()
