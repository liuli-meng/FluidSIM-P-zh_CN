# -*- coding: utf-8 -*-
"""Repair .rsrc VirtualSize / resource data-directory size after resource rebuild.

The resource rebuild in patch_pe_resources.py shrank .rsrc VirtualSize to the
exact (unaligned) length of the new resource blob.  Windows requires each
section's page-rounded virtual extent to be contiguous with the next section
(the gap between .rsrc and .reloc here), otherwise LoadLibrary fails with
STATUS_INVALID_IMAGE_FORMAT (0xC000007B, "损坏的映像").  For the last section
(.rsrc in fl_sim_p.exe) the shrunken size also left SizeOfImage inconsistent.

This script keeps the built resource payload untouched and only restores the
two header fields to the known-good original values from backup/bin:
  * section header .rsrc VirtualSize
  * optional header data directory[2] (Resource) Size
"""
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BACKUP_BIN = os.path.join(HERE, "backup", "bin")
BIN = os.path.normpath(os.path.join(HERE, "..", "Pneumatic软件", "Pneumatic", "bin"))
SAVE_DIR = os.path.join(HERE, "pre_rsrc_vsize_fix_backup")

TARGETS = ["fl_sim_p.exe", "ad_dsd.dll", "AdMoSim.dll", "fdezopc.dll"]


def parse(data):
    e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
    magic = struct.unpack_from("<H", data, e_lfanew + 24)[0]
    dd_base = e_lfanew + 24 + (96 if magic == 0x10B else 112)
    nsec = struct.unpack_from("<H", data, e_lfanew + 6)[0]
    optsz = struct.unpack_from("<H", data, e_lfanew + 20)[0]
    sa = struct.unpack_from("<I", data, e_lfanew + 24 + 32)[0]
    soi_off = e_lfanew + 24 + 56
    res_rva, res_size = struct.unpack_from("<II", data, dd_base + 16)
    sec_off = e_lfanew + 24 + optsz
    secs = []
    for i in range(nsec):
        off = sec_off + i * 40
        name = data[off:off + 8].rstrip(b"\0").decode("latin1")
        vs, va, rs, ra = struct.unpack_from("<IIII", data, off + 8)
        secs.append(dict(idx=i, name=name, off=off, vs=vs, va=va, rs=rs, ra=ra))
    rsrc = next(s for s in secs if s["name"] == ".rsrc" or s["va"] == res_rva)
    return dict(e_lfanew=e_lfanew, magic=magic, dd_base=dd_base, sa=sa,
                soi_off=soi_off, res_rva=res_rva, res_size=res_size,
                secs=secs, rsrc=rsrc)


def rsrc_entries(data, pe):
    """Return [(type, id, lang, size, crc_bytes)] plus count of data entries."""
    sec = pe["rsrc"]
    base = sec["ra"]  # start of the resource section; resource offsets are relative to it
    limit = pe["res_rva"] + pe["res_size"]
    out = []

    def walk(o, path, depth=0):
        assert 0 <= o < len(data)
        nnamed, nid = struct.unpack_from("<HH", data, o + 12)
        for i in range(nnamed + nid):
            name_or_id, data_off = struct.unpack_from("<II", data, o + 16 + i * 8)
            if data_off & 0x80000000:
                walk(base + (data_off & 0x7FFFFFFF), path, depth + 1)
            else:
                doff = base + data_off
                drva, dsz, cp, rsv = struct.unpack_from("<IIII", data, doff)
                assert drva >= pe["res_rva"] and drva + dsz <= limit, "resource outside declared range"
                assert doff + 16 + dsz <= len(data)
                out.append((tuple(path), dsz, data[doff + 16: doff + 16 + dsz]))
    walk(base, [], 0)
    return out


def check_image(data, pe, label):
    ok = True
    prev_end = None
    for sec in pe["secs"]:
        end = sec["va"] + ((sec["vs"] + pe["sa"] - 1) // pe["sa"]) * pe["sa"]
        if prev_end is not None and prev_end != sec["va"]:
            print(f"  {label}: GAP/OVERLAP before {sec['name']} (prev end 0x{prev_end:x}, va 0x{sec['va']:x})")
            ok = False
        prev_end = end
    soi = struct.unpack_from("<I", data, pe["soi_off"])[0]
    if prev_end != soi:
        print(f"  {label}: SizeOfImage 0x{soi:x} != aligned end 0x{prev_end:x}")
        ok = False
    return ok


def main():
    os.makedirs(SAVE_DIR, exist_ok=True)
    all_ok = True
    for name in TARGETS:
        cur_path = os.path.join(BIN, name)
        orig_path = os.path.join(BACKUP_BIN, name)
        with open(cur_path, "rb") as f:
            cur = bytearray(f.read())
        with open(orig_path, "rb") as f:
            orig = f.read()
        p_cur = parse(cur)
        p_orig = parse(orig)

        before_entries = rsrc_entries(cur, p_cur)

        save_path = os.path.join(SAVE_DIR, name)
        if not os.path.exists(save_path):
            shutil.copy2(cur_path, save_path)

        orig_vs = p_orig["rsrc"]["vs"]
        orig_dd = p_orig["res_size"]
        cur_vs = p_cur["rsrc"]["vs"]
        cur_dd = p_cur["res_size"]
        # sanity: rebuilt resource data must fit inside the original virtual size
        assert p_cur["res_rva"] == p_orig["res_rva"]
        assert cur_dd <= orig_vs and cur_vs <= orig_vs, "new .rsrc larger than original; refusing"

        struct.pack_into("<I", cur, p_cur["rsrc"]["off"] + 8, orig_vs)
        struct.pack_into("<I", cur, p_cur["dd_base"] + 16 + 4, orig_dd)
        p_cur = parse(cur)
        after_entries = rsrc_entries(cur, p_cur)
        assert before_entries == after_entries, f"{name}: resource payload changed!"

        try:
            with open(cur_path, "wb") as f:
                f.write(cur)
        except PermissionError as exc:
            print(f"{name}: SKIPPED, file is in use ({exc})")
            all_ok = False
            continue
        with open(cur_path, "rb") as f:
            check = f.read()
        p_chk = parse(check)
        good = rsrc_entries(check, p_chk) == before_entries and check_image(check, p_chk, name)
        all_ok = all_ok and good
        print(f"{name}: .rsrc VS 0x{cur_vs:x}->0x{orig_vs:x}, resource dir size 0x{cur_dd:x}->0x{orig_dd:x}, "
              f"payload entries {len(after_entries)} unchanged, image {'OK' if good else 'BAD'}")
    print("ALL OK" if all_ok else "FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
