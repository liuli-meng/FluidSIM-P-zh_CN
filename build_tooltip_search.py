"""Augment the localized FluidSIM executable with a search bar and label hints.

Paths are relative to this script so the workspace can be moved. For isolated
lab runs, override FLUIDSIM_TARGET_EXE and/or FLUIDSIM_SEARCH_BACKUP.
The builder is deterministic and idempotent: it always starts from the trusted
pre-search baseline and rewrites the target with the same tested bytes.
"""
import os
import shutil
import struct
import hashlib
import pefile
import capstone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TARGET_EXE = os.environ.get(
    "FLUIDSIM_TARGET_EXE",
    os.path.join(ROOT, "Pneumatic软件", "Pneumatic", "bin", "fl_sim_p.exe"),
)
BACKUP_EXE = os.environ.get(
    "FLUIDSIM_SEARCH_BACKUP",
    os.path.join(HERE, "backup", "fl_sim_p.exe.before_search_patch"),
)

# Output of the verified font-optimized clean build. This is the only input
# state the search builder accepts; copying an already-patched target as its
# own backup would otherwise corrupt the "before" reference.
BASELINE_SHA256 = "5692b7fe8c5f7c5c41d00b9081c0a19ad64243b041b88577903b4c9e77c5176a"

IMAGE_BASE = 0x400000

# Existing Win32 IAT slots (verified in fl_sim_p.exe)
IAT = {
    "CreateFontA":          0x5a3094,
    "GetStockObject":       0x5a30bc,
    "SetTextColor":         0x5a3138,
    "SetBkMode":            0x5a3144,
    "SelectObject":         0x5a3230,
    "SetBkColor":           0x5a3240,
    "DrawTextA":            0x5a3520,
    "GetSysColorBrush":     0x5a3554,
    "GetWindowTextLengthA": 0x5a35c4,
    "CallWindowProcA":      0x5a35dc,
    "GetWindowLongA":       0x5a365c,
    "GetDlgItem":           0x5a3660,
    "TranslateMessage":     0x5a3690,
    "DispatchMessageA":     0x5a3694,
    "IsWindow":             0x5a36a4,
    "SetWindowLongA":       0x5a36a8,
    "SetWindowPos":         0x5a36ac,
    "KillTimer":            0x5a36c0,
    "SetTimer":             0x5a36c4,
    "GetFocus":             0x5a36d0,
    "GetKeyState":          0x5a36ec,
    "MoveWindow":           0x5a36f0,
    "GetWindowTextA":       0x5a3740,
    "GetParent":            0x5a3748,
    "SetWindowTextA":       0x5a3760,
    "GetDC":                0x5a3778,
    "GetSysColor":          0x5a377c,
    "ReleaseDC":            0x5a3780,
    "SetFocus":             0x5a3788,
    "FillRect":             0x5a3798,
    "EnableWindow":         0x5a37a4,
    "SendMessageA":         0x5a37a8,
    "InvalidateRect":       0x5a37b8,
    "GetClientRect":        0x5a37bc,
    "CreateWindowExA":      0x5a37f8,
}

# Existing FluidSIM functions & globals
APP = {
    "g_docs":           0x687600,
    "g_keyTbl":         0x6883b0,
    "g_langId":         0x5c8fec,
    "kFolderTab":       0x5c7870,
    "kParentFolder":    0x5cd86c,
    "SymFrame_GetDoc":  0x418b90,
    "MDIChild_OnSize":  0x58d385,
    "Sym_GetAttr":      0x4f2c80,
    "Lang_Translate":   0x4b1570,
    "Doc_GetViewSize":  0x55bcf0,
    "Doc_SetExtent":    0x55bc80,
    "Sym_UpdateGeo":    0x44aff0,
    "Sym_RelayoutAll":  0x517560,
    "ChkStk":           0x561a60,
    "AfxGetThread":     0x57ae67,
}

# GB2312 Level-1 pinyin initial boundaries (sorted ascending by 16-bit GBK code)
GB2312_PY_BOUNDS = [
    (0xB0A1, ord('a')), (0xB0C5, ord('b')), (0xB2C1, ord('c')), (0xB4EE, ord('d')),
    (0xB6EA, ord('e')), (0xB7A2, ord('f')), (0xB8C1, ord('g')), (0xB9FE, ord('h')),
    (0xBBF7, ord('j')), (0xBFA6, ord('k')), (0xC0AC, ord('l')), (0xC2E8, ord('m')),
    (0xC4C3, ord('n')), (0xC5B6, ord('o')), (0xC5BE, ord('p')), (0xC6DA, ord('q')),
    (0xC8BB, ord('r')), (0xC8F6, ord('s')), (0xCBFA, ord('t')), (0xCDDA, ord('w')),
    (0xCEF4, ord('x')), (0xD1B9, ord('y')), (0xD4D1, ord('z')),
]

# Exact overrides for Level-2 / domain-preferred polyphonic Hanzi
PY_OVERRIDES = [
    ("耦", ord('o')),
    ("阈", ord('y')),
    ("弹", ord('t')),
    ("调", ord('t')),
]


class X86Asm:
    """Minimal structured 32-bit x86 assembler with symbolic labels & fixups."""
    def __init__(self, base_va: int):
        self.base_va = base_va
        self.buf = bytearray()
        self.labels = {}
        self.fixups = []  # (offset, kind, target_name, insn_end_offset)

    def here(self) -> int:
        return self.base_va + len(self.buf)

    def align(self, n: int, pad: int = 0x90):
        while len(self.buf) % n != 0:
            self.buf.append(pad)

    def label(self, name: str):
        assert name not in self.labels, f"duplicate label {name}"
        self.labels[name] = self.here()

    def db(self, data: bytes):
        self.buf.extend(data)

    def dw(self, val: int):
        self.buf.extend(struct.pack("<H", val & 0xffff))

    def dd(self, val: int):
        self.buf.extend(struct.pack("<I", val & 0xffffffff))

    def cstr(self, name: str, text: str, encoding: str = "gbk"):
        self.label(name)
        self.db(text.encode(encoding) + b"\x00")

    def emit(self, bs: bytes):
        self.buf.extend(bs)

    def u32(self, val: int):
        self.buf.extend(struct.pack("<I", val & 0xffffffff))

    def rel32_to(self, target):
        pos = len(self.buf)
        self.u32(0)
        if isinstance(target, int):
            disp = target - (self.base_va + pos + 4)
            struct.pack_into("<i", self.buf, pos, disp)
        else:
            self.fixups.append((pos, "rel32", target, pos + 4))

    def abs32_to(self, target):
        pos = len(self.buf)
        self.u32(0)
        if isinstance(target, int):
            struct.pack_into("<I", self.buf, pos, target)
        else:
            self.fixups.append((pos, "abs32", target, 0))

    def call_rel(self, target):
        self.emit(b"\xe8")
        self.rel32_to(target)

    def jmp_rel(self, target):
        self.emit(b"\xe9")
        self.rel32_to(target)

    def jcc_rel(self, op2: bytes, target):
        assert len(op2) == 2 and op2[0] == 0x0f
        self.emit(op2)
        self.rel32_to(target)

    def je(self, t):  self.jcc_rel(b"\x0f\x84", t)
    def jne(self, t): self.jcc_rel(b"\x0f\x85", t)
    def jl(self, t):  self.jcc_rel(b"\x0f\x8c", t)
    def jge(self, t): self.jcc_rel(b"\x0f\x8d", t)
    def jle(self, t): self.jcc_rel(b"\x0f\x8e", t)
    def jg(self, t):  self.jcc_rel(b"\x0f\x8f", t)
    def jb(self, t):  self.jcc_rel(b"\x0f\x82", t)
    def jae(self, t): self.jcc_rel(b"\x0f\x83", t)
    def jbe(self, t): self.jcc_rel(b"\x0f\x86", t)
    def ja(self, t):  self.jcc_rel(b"\x0f\x87", t)

    def call_iat(self, name: str):
        self.emit(b"\xff\x15")
        self.u32(IAT[name])

    def push_imm(self, val):
        if isinstance(val, int):
            if -128 <= val <= 127:
                self.emit(b"\x6a" + struct.pack("<b", val))
            else:
                self.emit(b"\x68")
                self.u32(val)
        else:
            self.emit(b"\x68")
            self.abs32_to(val)

    def mov_mem_imm(self, sym: str, val: int):
        self.emit(b"\xc7\x05")
        self.abs32_to(sym)
        self.u32(val)

    def mov_reg_mem(self, opcode_rm: bytes, sym: str):
        self.emit(opcode_rm)
        self.abs32_to(sym)

    def mov_mem_reg(self, opcode_mr: bytes, sym: str):
        self.emit(opcode_mr)
        self.abs32_to(sym)

    def finalize(self) -> bytes:
        for pos, kind, target, end_off in self.fixups:
            addr = self.labels[target]
            if kind == "rel32":
                disp = addr - (self.base_va + end_off)
                struct.pack_into("<i", self.buf, pos, disp)
            elif kind == "abs32":
                struct.pack_into("<I", self.buf, pos, addr)
        return bytes(self.buf)


def build_section_code(sec_va: int) -> tuple[bytes, dict]:
    a = X86Asm(sec_va)

    # ------------------------------------------------------------
    # 1. Data & Globals (placed first so offsets are clean)
    # ------------------------------------------------------------
    a.label("g_hSymFrame");     a.dd(0)
    a.label("g_hSymView");      a.dd(0)
    a.label("g_symDocId");      a.dd(0)
    a.label("g_origFrameProc"); a.dd(0)
    a.label("g_origEditProc");  a.dd(0)
    a.label("g_origViewProc");  a.dd(0)
    a.label("g_hFont");         a.dd(0)
    a.label("g_hSearchLabel");  a.dd(0)
    a.label("g_hSearchEdit");   a.dd(0)
    a.label("g_hClearBtn");     a.dd(0)
    a.label("g_matchCount");    a.dd(0)
    a.label("g_startupSynced"); a.dd(0)
    # Room for the full 511-byte ANSI edit text plus NUL.
    a.label("g_searchBuf");     a.db(b"\x00" * 516)

    a.cstr("s_STATIC",      "STATIC")
    a.cstr("s_EDIT",        "EDIT")
    a.cstr("s_BUTTON",      "BUTTON")
    a.cstr("s_Font",        "Microsoft YaHei")
    a.cstr("s_Label",       "搜索:")
    a.cstr("s_Clear",       "清空")
    a.cstr("s_Placeholder", "输入名称/拼音 (Ctrl+F)")
    a.cstr("s_NoMatch",     "未找到匹配的元件")
    a.cstr("s_Empty",       "")

    a.align(4, 0x00)
    a.label("t_PyBounds")
    for code, ch in GB2312_PY_BOUNDS:
        a.dw(code)
        a.db(bytes([ch, 0]))
    a.dd(0)

    a.label("t_PyOverrides")
    for hz, ch in PY_OVERRIDES:
        b = hz.encode("gbk")
        assert len(b) == 2
        a.dw((b[0] << 8) | b[1])
        a.db(bytes([ch, 0]))
    a.dd(0)

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 2a. Helper: MakePinyinStr(const char* src, char* dst, int dstMax) __cdecl
    # ------------------------------------------------------------
    a.label("MakePinyinStr")
    a.emit(b"\x53\x55\x56\x57")                  # push ebx, ebp, esi, edi
    a.emit(b"\x8b\x74\x24\x14")                  # esi = src
    a.emit(b"\x8b\x7c\x24\x18")                  # edi = dst
    a.emit(b"\x8b\x6c\x24\x1c")                  # ebp = dstMax
    a.emit(b"\x85\xff"); a.je("mpy_ret")
    a.emit(b"\x85\xed"); a.jle("mpy_ret")
    a.emit(b"\x4d")                              # ebp = dstMax - 1 (leave room for NUL)
    a.emit(b"\x8d\x2c\x2f")                      # ebp = dstEnd = dst + dstMax - 1
    a.emit(b"\x85\xf6"); a.je("mpy_nul")

    a.label("mpy_loop")
    a.emit(b"\x39\xef"); a.jae("mpy_nul")        # if edi >= dstEnd: stop
    a.emit(b"\x8a\x06")                          # al = *src
    a.emit(b"\x84\xc0"); a.je("mpy_nul")
    a.emit(b"\x3c\x81"); a.jae("mpy_gbk")
    a.emit(b"\x88\x07")                          # *dst++ = al
    a.emit(b"\x46\x47")
    a.jmp_rel("mpy_loop")

    a.label("mpy_gbk")
    a.emit(b"\x8a\x5e\x01")                      # bl = src[1]
    a.emit(b"\x84\xdb"); a.je("mpy_nul")
    a.emit(b"\x0f\xb6\xc0")                      # eax = lead
    a.emit(b"\xc1\xe0\x08")                      # eax <<= 8
    a.emit(b"\x0f\xb6\xdb")                      # ebx = trail
    a.emit(b"\x09\xd8")                          # eax = (lead<<8)|trail
    a.emit(b"\x83\xc6\x02")                      # src += 2

    # Check override table
    a.emit(b"\xba"); a.abs32_to("t_PyOverrides")
    a.label("mpy_ov_loop")
    a.emit(b"\x0f\xb7\x0a")                      # ecx = word [edx]
    a.emit(b"\x85\xc9"); a.je("mpy_chk_bounds")
    a.emit(b"\x39\xc8"); a.je("mpy_ov_hit")
    a.emit(b"\x83\xc2\x04")
    a.jmp_rel("mpy_ov_loop")
    a.label("mpy_ov_hit")
    a.emit(b"\x8a\x42\x02")                      # al = override char
    a.emit(b"\x88\x07\x47")
    a.jmp_rel("mpy_loop")

    a.label("mpy_chk_bounds")
    a.emit(b"\x3d\xa1\xb0\x00\x00"); a.jb("mpy_space")
    a.emit(b"\x3d\xf9\xd7\x00\x00"); a.ja("mpy_space")
    a.emit(b"\xba"); a.abs32_to("t_PyBounds")
    a.emit(b"\xb3\x61")                          # bl = 'a'
    a.label("mpy_bd_loop")
    a.emit(b"\x0f\xb7\x0a")                      # ecx = bound start code
    a.emit(b"\x85\xc9"); a.je("mpy_bd_done")
    a.emit(b"\x39\xc8"); a.jb("mpy_bd_done")
    a.emit(b"\x8a\x5a\x02")                      # bl = bound letter
    a.emit(b"\x83\xc2\x04")
    a.jmp_rel("mpy_bd_loop")
    a.label("mpy_bd_done")
    a.emit(b"\x88\x1f\x47")
    a.jmp_rel("mpy_loop")

    a.label("mpy_space")
    a.emit(b"\xc6\x07\x20\x47")                  # non-Hanzi GBK -> space
    a.jmp_rel("mpy_loop")

    a.label("mpy_nul")
    a.emit(b"\xc6\x07\x00")
    a.label("mpy_ret")
    a.emit(b"\x5f\x5e\x5d\x5b\xc3")

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 2b. Helper: MatchGbkCI_Len(const char* hay, const char* needle, int needleLen) __cdecl
    # ------------------------------------------------------------
    a.label("MatchGbkCI_Len")
    a.emit(b"\x53\x55\x56\x57")                  # push ebx, ebp, esi, edi
    a.emit(b"\x8b\x74\x24\x14")                  # esi = hay
    a.emit(b"\x8b\x7c\x24\x18")                  # edi = needle
    a.emit(b"\x8b\x54\x24\x1c")                  # edx = needleLen
    a.emit(b"\x85\xf6"); a.je("mgl_fail")
    a.emit(b"\x85\xff"); a.je("mgl_fail")
    a.emit(b"\x85\xd2"); a.jle("mgl_fail")
    a.emit(b"\x01\xfa")                          # edx = needleEnd = needle + needleLen
    a.emit(b"\x52")                              # [esp] = needleEnd (stack depth +4)

    a.label("mgl_outer")
    a.emit(b"\x8a\x06")                          # al = *hay
    a.emit(b"\x84\xc0"); a.je("mgl_fail_pop")
    a.emit(b"\x89\xf3")                          # ebx = s1
    a.emit(b"\x89\xfd")                          # ebp = s2

    a.label("mgl_inner")
    a.emit(b"\x3b\x2c\x24"); a.jae("mgl_ok_pop") # if s2 >= needleEnd -> matched!
    a.emit(b"\x8a\x4d\x00")                      # cl = *s2
    a.emit(b"\x8a\x03")                          # al = *s1
    a.emit(b"\x84\xc0"); a.je("mgl_next_hay")

    a.emit(b"\x3c\x81"); a.jae("mgl_gbk")
    a.emit(b"\x80\xf9\x81"); a.jae("mgl_next_hay")

    # ASCII case-folding
    a.emit(b"\x3c\x41"); a.jb("mgl_chk_cl")
    a.emit(b"\x3c\x5a"); a.ja("mgl_chk_cl")
    a.emit(b"\x04\x20")
    a.label("mgl_chk_cl")
    a.emit(b"\x80\xf9\x41"); a.jb("mgl_cmp_ascii")
    a.emit(b"\x80\xf9\x5a"); a.ja("mgl_cmp_ascii")
    a.emit(b"\x80\xc1\x20")
    a.label("mgl_cmp_ascii")
    a.emit(b"\x38\xc8"); a.jne("mgl_next_hay")
    a.emit(b"\x43\x45")
    a.jmp_rel("mgl_inner")

    a.label("mgl_gbk")
    a.emit(b"\x38\xc8"); a.jne("mgl_next_hay")
    a.emit(b"\x8d\x45\x01")                      # eax = s2 + 1
    a.emit(b"\x3b\x04\x24"); a.jae("mgl_gbk_tail1")
    a.emit(b"\x8a\x53\x01")                      # dl = s1[1]
    a.emit(b"\x8a\x75\x01")                      # dh = s2[1]
    a.emit(b"\x84\xd2"); a.je("mgl_next_hay")
    a.emit(b"\x38\xf2"); a.jne("mgl_next_hay")
    a.emit(b"\x83\xc3\x02\x83\xc5\x02")
    a.jmp_rel("mgl_inner")
    a.label("mgl_gbk_tail1")
    a.emit(b"\x43\x45")
    a.jmp_rel("mgl_inner")

    a.label("mgl_next_hay")
    a.emit(b"\x80\x3e\x81"); a.jb("mgl_adv1")
    a.emit(b"\x80\x7e\x01\x00"); a.je("mgl_adv1")
    a.emit(b"\x83\xc6\x02")
    a.jmp_rel("mgl_outer")
    a.label("mgl_adv1")
    a.emit(b"\x46")
    a.jmp_rel("mgl_outer")

    a.label("mgl_ok_pop")
    a.emit(b"\x5a")
    a.emit(b"\xb8\x01\x00\x00\x00")
    a.emit(b"\x5f\x5e\x5d\x5b\xc3")
    a.label("mgl_fail_pop")
    a.emit(b"\x5a")
    a.label("mgl_fail")
    a.emit(b"\x31\xc0")
    a.emit(b"\x5f\x5e\x5d\x5b\xc3")

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 2c. Helper: MatchQueryTokens(sh, disp, py, query) __cdecl
    #     Returns 1 iff query has >=1 space-separated token and ALL match
    #     any of (disp, sh, py).
    # ------------------------------------------------------------
    a.label("MatchQueryTokens")
    a.emit(b"\x55\x89\xe5")
    a.emit(b"\x53\x56\x57")
    # [ebp+8]=sh, [ebp+0xc]=disp, [ebp+0x10]=py, [ebp+0x14]=query
    a.emit(b"\x8b\x75\x14")                      # esi = cur
    a.emit(b"\x85\xf6"); a.je("mqt_fail")
    a.emit(b"\x31\xdb")                          # ebx = token_count = 0

    a.label("mqt_skip_ws")
    a.emit(b"\x8a\x06")
    a.emit(b"\x84\xc0"); a.je("mqt_end_q")
    a.emit(b"\x3c\x20"); a.je("mqt_ws_next")
    a.emit(b"\x3c\x09"); a.jne("mqt_tok_start")
    a.label("mqt_ws_next")
    a.emit(b"\x46")
    a.jmp_rel("mqt_skip_ws")

    a.label("mqt_tok_start")
    a.emit(b"\x89\xf7")                          # edi = tok_start
    a.label("mqt_scan_tok")
    a.emit(b"\x8a\x06")
    a.emit(b"\x84\xc0"); a.je("mqt_tok_end")
    a.emit(b"\x3c\x20"); a.je("mqt_tok_end")
    a.emit(b"\x3c\x09"); a.je("mqt_tok_end")
    a.emit(b"\x46")
    a.jmp_rel("mqt_scan_tok")

    a.label("mqt_tok_end")
    a.emit(b"\x89\xf0\x29\xf8")                  # eax = tokLen = cur - tok_start
    a.emit(b"\x43")                              # token_count++
    a.emit(b"\x50")                              # save tokLen in stack or register (save push eax)
    # Try disp
    a.emit(b"\x50\x57\xff\x75\x0c")
    a.call_rel("MatchGbkCI_Len")
    a.emit(b"\x83\xc4\x0c")
    a.emit(b"\x85\xc0"); a.jne("mqt_tok_ok")
    # Try sh
    a.emit(b"\x8b\x04\x24")                      # reload tokLen
    a.emit(b"\x50\x57\xff\x75\x08")
    a.call_rel("MatchGbkCI_Len")
    a.emit(b"\x83\xc4\x0c")
    a.emit(b"\x85\xc0"); a.jne("mqt_tok_ok")
    # Try py
    a.emit(b"\x8b\x04\x24")                      # reload tokLen
    a.emit(b"\x50\x57\xff\x75\x10")
    a.call_rel("MatchGbkCI_Len")
    a.emit(b"\x83\xc4\x0c")
    a.emit(b"\x85\xc0"); a.je("mqt_fail_pop")

    a.label("mqt_tok_ok")
    a.emit(b"\x83\xc4\x04")                      # discard saved tokLen
    a.jmp_rel("mqt_skip_ws")

    a.label("mqt_end_q")
    a.emit(b"\x31\xc0\x85\xdb\x0f\x9f\xc0")      # eax = (token_count > 0) ? 1 : 0
    a.emit(b"\x5f\x5e\x5b\x89\xec\x5d\xc3")

    a.label("mqt_fail_pop")
    a.emit(b"\x83\xc4\x04")
    a.label("mqt_fail")
    a.emit(b"\x31\xc0")
    a.emit(b"\x5f\x5e\x5b\x89\xec\x5d\xc3")

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 3. Helper: ApplySearchFilter() __cdecl
    # ------------------------------------------------------------
    a.label("ApplySearchFilter")
    a.emit(b"\x53\x56\x57")
    a.mov_mem_imm("g_searchBuf", 0)
    a.mov_reg_mem(b"\x8b\x35", "g_hSearchEdit")
    a.emit(b"\x85\xf6"); a.je("asf_done")
    a.push_imm(512)
    a.push_imm("g_searchBuf")
    a.emit(b"\x56")
    a.call_iat("GetWindowTextA")

    # Trim leading spaces/tabs
    a.emit(b"\xbe"); a.abs32_to("g_searchBuf")
    a.emit(b"\x89\xf7")
    a.label("asf_ltrim")
    a.emit(b"\x8a\x06")
    a.emit(b"\x3c\x20"); a.je("asf_ltrim_next")
    a.emit(b"\x3c\x09"); a.jne("asf_copy_trim")
    a.label("asf_ltrim_next")
    a.emit(b"\x46")
    a.jmp_rel("asf_ltrim")

    a.label("asf_copy_trim")
    a.emit(b"\x89\xfb")
    a.label("asf_cp_loop")
    a.emit(b"\x8a\x06\x88\x07\x46\x47\x84\xc0")
    a.jne("asf_cp_loop")
    a.emit(b"\x83\xef\x02")
    a.label("asf_rtrim")
    a.emit(b"\x39\xdf"); a.jb("asf_trimmed")
    a.emit(b"\x8a\x07")
    a.emit(b"\x3c\x20"); a.je("asf_rtrim_z")
    a.emit(b"\x3c\x09"); a.jne("asf_trimmed")
    a.label("asf_rtrim_z")
    a.emit(b"\xc6\x07\x00\x4f")
    a.jmp_rel("asf_rtrim")

    a.label("asf_trimmed")
    a.mov_reg_mem(b"\x8b\x1d", "g_hClearBtn")
    a.emit(b"\x85\xdb"); a.je("asf_relayout")
    a.emit(b"\x31\xc0")
    a.emit(b"\x80\x3d"); a.abs32_to("g_searchBuf"); a.emit(b"\x00")
    a.emit(b"\x0f\x95\xc0\x50\x53")
    a.call_iat("EnableWindow")

    a.label("asf_relayout")
    a.mov_reg_mem(b"\xa1", "g_symDocId")
    a.emit(b"\x85\xc0"); a.jle("asf_done")
    a.emit(b"\x50")
    a.call_rel(APP["Sym_RelayoutAll"])
    a.emit(b"\x83\xc4\x04")

    a.mov_reg_mem(b"\xa1", "g_hSymView")
    a.emit(b"\x85\xc0"); a.je("asf_done")
    a.emit(b"\x89\xc6")                          # esi = g_hSymView
    a.push_imm(0); a.push_imm(6); a.push_imm(0x115); a.emit(b"\x56") # WM_VSCROLL SB_TOP
    a.call_iat("SendMessageA")
    a.push_imm(0); a.push_imm(6); a.push_imm(0x114); a.emit(b"\x56") # WM_HSCROLL SB_LEFT
    a.call_iat("SendMessageA")
    a.push_imm(1); a.push_imm(0); a.emit(b"\x56") # InvalidateRect(view, NULL, TRUE)
    a.call_iat("InvalidateRect")

    a.label("asf_done")
    a.emit(b"\x5f\x5e\x5b\xc3")

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 4a. Edit_WndProc(hwnd, msg, wParam, lParam) __stdcall
    #     Draws grey placeholder when empty & unfocused.
    # ------------------------------------------------------------
    a.label("Edit_WndProc")
    a.emit(b"\x55\x89\xe5")
    a.emit(b"\x83\xec\x10")                      # RECT at ebp-16
    a.emit(b"\x53\x56\x57")
    a.mov_reg_mem(b"\xa1", "g_origEditProc")
    a.emit(b"\x85\xc0"); a.je("ewp_ret0")
    a.emit(b"\xff\x75\x14\xff\x75\x10\xff\x75\x0c\xff\x75\x08\x50")
    a.call_iat("CallWindowProcA")
    a.emit(b"\x89\xc3")                          # ebx = orig_ret

    a.emit(b"\x8b\x45\x0c")                      # msg
    a.emit(b"\x83\xf8\x07"); a.je("ewp_inval")   # WM_SETFOCUS
    a.emit(b"\x83\xf8\x08"); a.je("ewp_inval")   # WM_KILLFOCUS
    a.emit(b"\x83\xf8\x0f"); a.jne("ewp_done")   # WM_PAINT

    # Check empty & unfocused
    a.emit(b"\xff\x75\x08")
    a.call_iat("GetWindowTextLengthA")
    a.emit(b"\x85\xc0"); a.jne("ewp_done")
    a.call_iat("GetFocus")
    a.emit(b"\x3b\x45\x08"); a.je("ewp_done")

    a.emit(b"\xff\x75\x08")
    a.call_iat("GetDC")
    a.emit(b"\x85\xc0"); a.je("ewp_done")
    a.emit(b"\x89\xc6")                          # esi = hdc
    a.emit(b"\x8d\x45\xf0\x50\xff\x75\x08")
    a.call_iat("GetClientRect")
    a.emit(b"\x83\x45\xf0\x04")                  # rc.left += 4
    a.mov_reg_mem(b"\xa1", "g_hFont")
    a.emit(b"\x50\x56")
    a.call_iat("SelectObject")
    a.emit(b"\x89\xc7")                          # edi = oldFont
    a.push_imm(0x999999)                         # grey text
    a.emit(b"\x56")
    a.call_iat("SetTextColor")
    a.push_imm(1)                                # TRANSPARENT
    a.emit(b"\x56")
    a.call_iat("SetBkMode")
    a.push_imm(0x24)                             # DT_LEFT|DT_VCENTER|DT_SINGLELINE
    a.emit(b"\x8d\x45\xf0\x50")
    a.push_imm(-1)
    a.push_imm("s_Placeholder")
    a.emit(b"\x56")
    a.call_iat("DrawTextA")
    a.emit(b"\x57\x56")
    a.call_iat("SelectObject")
    a.emit(b"\x56\xff\x75\x08")
    a.call_iat("ReleaseDC")
    a.jmp_rel("ewp_done")

    a.label("ewp_inval")
    a.push_imm(1); a.push_imm(0); a.emit(b"\xff\x75\x08")
    a.call_iat("InvalidateRect")

    a.label("ewp_done")
    a.emit(b"\x89\xd8")
    a.emit(b"\x5f\x5e\x5b\x89\xec\x5d\xc2\x10\x00")
    a.label("ewp_ret0")
    a.emit(b"\x31\xc0\x5f\x5e\x5b\x89\xec\x5d\xc2\x10\x00")

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 4b. SymView_WndProc(hwnd, msg, wParam, lParam) __stdcall
    #     Draws "未找到匹配的元件" on empty search results.
    # ------------------------------------------------------------
    a.label("SymView_WndProc")
    a.emit(b"\x55\x89\xe5")
    a.emit(b"\x83\xec\x10")                      # RECT at ebp-16
    a.emit(b"\x53\x56\x57")
    a.mov_reg_mem(b"\xa1", "g_origViewProc")
    a.emit(b"\x85\xc0"); a.je("svw_ret0")
    a.emit(b"\xff\x75\x14\xff\x75\x10\xff\x75\x0c\xff\x75\x08\x50")
    a.call_iat("CallWindowProcA")
    a.emit(b"\x89\xc3")                          # ebx = orig_ret

    a.emit(b"\x8b\x45\x0c")
    a.emit(b"\x83\xf8\x0f"); a.je("svw_chk_empty") # WM_PAINT
    a.emit(b"\x3d\x18\x03\x00\x00"); a.jne("svw_done") # WM_PRINTCLIENT

    a.label("svw_chk_empty")
    a.emit(b"\x80\x3d"); a.abs32_to("g_searchBuf"); a.emit(b"\x00")
    a.je("svw_done")
    a.mov_reg_mem(b"\xa1", "g_matchCount")
    a.emit(b"\x85\xc0"); a.jne("svw_done")

    a.emit(b"\x8b\x75\x10")                      # esi = (HDC)wParam
    a.emit(b"\x85\xf6"); a.jne("svw_draw")
    a.emit(b"\xff\x75\x08")
    a.call_iat("GetDC")
    a.emit(b"\x89\xc6")
    a.emit(b"\x85\xf6"); a.je("svw_done")

    a.label("svw_draw")
    a.emit(b"\x8d\x45\xf0\x50\xff\x75\x08")
    a.call_iat("GetClientRect")
    a.mov_reg_mem(b"\xa1", "g_hFont")
    a.emit(b"\x50\x56")
    a.call_iat("SelectObject")
    a.emit(b"\x89\xc7")                          # edi = oldFont
    a.push_imm(0x808080)
    a.emit(b"\x56")
    a.call_iat("SetTextColor")
    a.push_imm(1)                                # TRANSPARENT
    a.emit(b"\x56")
    a.call_iat("SetBkMode")
    a.push_imm(0x25)                             # DT_CENTER|DT_VCENTER|DT_SINGLELINE
    a.emit(b"\x8d\x45\xf0\x50")
    a.push_imm(-1)
    a.push_imm("s_NoMatch")
    a.emit(b"\x56")
    a.call_iat("DrawTextA")
    a.emit(b"\x57\x56")
    a.call_iat("SelectObject")
    a.emit(b"\x83\x7d\x10\x00"); a.jne("svw_done")
    a.emit(b"\x56\xff\x75\x08")
    a.call_iat("ReleaseDC")

    a.label("svw_done")
    a.emit(b"\x89\xd8\x5f\x5e\x5b\x89\xec\x5d\xc2\x10\x00")
    a.label("svw_ret0")
    a.emit(b"\x31\xc0\x5f\x5e\x5b\x89\xec\x5d\xc2\x10\x00")

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 4c. SymFrame_WndProc(hwnd, msg, wParam, lParam) __stdcall
    # ------------------------------------------------------------
    a.label("SymFrame_WndProc")
    a.emit(b"\x55\x89\xe5")
    a.emit(b"\x83\xec\x10")
    a.emit(b"\x53\x56\x57")

    a.emit(b"\x8b\x45\x0c")

    # WM_ERASEBKGND = 0x14
    a.emit(b"\x3d\x14\x00\x00\x00")
    a.jne("sfw_chk_ctlcolor")
    a.emit(b"\x8d\x45\xf0\x50\xff\x75\x08")
    a.call_iat("GetClientRect")
    a.emit(b"\xc7\x45\xfc\x1c\x00\x00\x00")
    a.push_imm(15)
    a.call_iat("GetSysColorBrush")
    a.emit(b"\x50\x8d\x45\xf0\x50\xff\x75\x10")
    a.call_iat("FillRect")
    a.emit(b"\xb8\x01\x00\x00\x00")
    a.jmp_rel("sfw_ret")

    # WM_CTLCOLORSTATIC = 0x138
    a.label("sfw_chk_ctlcolor")
    a.emit(b"\x3d\x38\x01\x00\x00")
    a.jne("sfw_chk_cmd")
    a.push_imm(15)
    a.call_iat("GetSysColor")
    a.emit(b"\x50\xff\x75\x10")
    a.call_iat("SetBkColor")
    a.push_imm(15)
    a.call_iat("GetSysColorBrush")
    a.jmp_rel("sfw_ret")

    # WM_COMMAND = 0x111
    a.label("sfw_chk_cmd")
    a.emit(b"\x3d\x11\x01\x00\x00")
    a.jne("sfw_chk_timer")
    a.emit(b"\x8b\x45\x10")
    a.emit(b"\x89\xc2\x81\xe2\xff\xff\x00\x00\xc1\xe8\x10")
    a.emit(b"\x81\xfa\x01\x77\x00\x00"); a.jne("sfw_chk_clear")
    a.emit(b"\x3d\x00\x03\x00\x00"); a.jne("sfw_call_orig")
    a.push_imm(0); a.push_imm(50); a.push_imm(0x7710); a.emit(b"\xff\x75\x08")
    a.call_iat("SetTimer")
    a.emit(b"\x31\xc0")
    a.jmp_rel("sfw_ret")

    a.label("sfw_chk_clear")
    a.emit(b"\x81\xfa\x02\x77\x00\x00"); a.jne("sfw_call_orig")
    a.emit(b"\x85\xc0"); a.jne("sfw_call_orig")
    a.mov_reg_mem(b"\x8b\x35", "g_hSearchEdit")
    a.emit(b"\x85\xf6"); a.je("sfw_clr_ret")
    a.push_imm("s_Empty"); a.emit(b"\x56")
    a.call_iat("SetWindowTextA")
    a.emit(b"\x56")
    a.call_iat("SetFocus")
    a.label("sfw_clr_ret")
    a.emit(b"\x31\xc0")
    a.jmp_rel("sfw_ret")

    # WM_TIMER = 0x113
    a.label("sfw_chk_timer")
    a.emit(b"\x3d\x13\x01\x00\x00")
    a.jne("sfw_chk_destroy")
    a.emit(b"\x81\x7d\x10\x10\x77\x00\x00"); a.jne("sfw_chk_sync_timer")
    a.push_imm(0x7710); a.emit(b"\xff\x75\x08")
    a.call_iat("KillTimer")
    a.call_rel("ApplySearchFilter")
    a.emit(b"\x31\xc0")
    a.jmp_rel("sfw_ret")

    a.label("sfw_chk_sync_timer")
    a.emit(b"\x81\x7d\x10\x11\x77\x00\x00"); a.jne("sfw_call_orig")
    a.push_imm(0x7711); a.emit(b"\xff\x75\x08")
    a.call_iat("KillTimer")
    a.emit(b"\x80\x3d"); a.abs32_to("g_searchBuf"); a.emit(b"\x00")
    a.jne("sfw_clr_ret")
    a.mov_reg_mem(b"\xa1", "g_symDocId")
    a.emit(b"\x85\xc0"); a.jle("sfw_clr_ret")
    a.emit(b"\x50")
    a.call_rel(APP["Sym_RelayoutAll"])
    a.emit(b"\x83\xc4\x04")
    a.emit(b"\x31\xc0")
    a.jmp_rel("sfw_ret")

    # WM_DESTROY = 0x02
    a.label("sfw_chk_destroy")
    a.emit(b"\x83\xf8\x02"); a.jne("sfw_call_orig")
    a.mov_reg_mem(b"\x8b\x35", "g_origFrameProc")
    a.mov_mem_imm("g_hSymFrame", 0)
    a.mov_mem_imm("g_hSymView", 0)
    a.mov_mem_imm("g_hSearchLabel", 0)
    a.mov_mem_imm("g_hSearchEdit", 0)
    a.mov_mem_imm("g_hClearBtn", 0)
    a.mov_mem_imm("g_origFrameProc", 0)
    a.mov_mem_imm("g_origEditProc", 0)
    a.mov_mem_imm("g_origViewProc", 0)
    a.mov_mem_imm("g_matchCount", 0)
    a.mov_mem_imm("g_startupSynced", 0)
    a.mov_mem_imm("g_searchBuf", 0)
    a.emit(b"\x85\xf6"); a.je("sfw_clr_ret")
    a.emit(b"\xff\x75\x14\xff\x75\x10\xff\x75\x0c\xff\x75\x08\x56")
    a.call_iat("CallWindowProcA")
    a.jmp_rel("sfw_ret")

    a.label("sfw_call_orig")
    a.mov_reg_mem(b"\x8b\x35", "g_origFrameProc")
    a.emit(b"\xff\x75\x14\xff\x75\x10\xff\x75\x0c\xff\x75\x08\x56")
    a.call_iat("CallWindowProcA")

    a.label("sfw_ret")
    a.emit(b"\x5f\x5e\x5b\x89\xec\x5d\xc2\x10\x00")

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 5. Helper: EnsureAndLayoutSearchBar(HWND hwndFrame, int docId) __cdecl
    # ------------------------------------------------------------
    a.label("EnsureAndLayoutSearchBar")
    a.emit(b"\x55\x89\xe5")
    a.emit(b"\x83\xec\x10")
    a.emit(b"\x53\x56\x57")

    a.emit(b"\x8b\x7d\x08")                      # edi = hwndFrame
    a.emit(b"\x85\xff"); a.je("eals_ret")
    a.emit(b"\x8b\x45\x0c")                      # docId
    a.emit(b"\x85\xc0"); a.jle("eals_ret")
    a.mov_mem_reg(b"\xa3", "g_symDocId")
    a.emit(b"\x89\xf8")
    a.mov_mem_reg(b"\xa3", "g_hSymFrame")

    a.mov_reg_mem(b"\xa1", "g_hSearchEdit")
    a.emit(b"\x85\xc0"); a.je("eals_create")
    a.emit(b"\x50")
    a.call_iat("IsWindow")
    a.emit(b"\x85\xc0"); a.jne("eals_layout")

    a.label("eals_create")
    a.push_imm(-16); a.emit(b"\x57")
    a.call_iat("GetWindowLongA")
    a.emit(b"\x0d\x00\x00\x00\x02")
    a.emit(b"\x50"); a.push_imm(-16); a.emit(b"\x57")
    a.call_iat("SetWindowLongA")

    a.mov_reg_mem(b"\xa1", "g_origFrameProc")
    a.emit(b"\x85\xc0"); a.jne("eals_font")
    a.push_imm("SymFrame_WndProc"); a.push_imm(-4); a.emit(b"\x57")
    a.call_iat("SetWindowLongA")
    a.mov_mem_reg(b"\xa3", "g_origFrameProc")

    a.label("eals_font")
    a.mov_reg_mem(b"\xa1", "g_hFont")
    a.emit(b"\x85\xc0"); a.jne("eals_mk_ctrls")
    a.push_imm("s_Font")
    a.push_imm(0); a.push_imm(0); a.push_imm(0); a.push_imm(0)
    a.push_imm(1)
    a.push_imm(0); a.push_imm(0); a.push_imm(0)
    a.push_imm(400)
    a.push_imm(0); a.push_imm(0); a.push_imm(0)
    a.push_imm(-13)
    a.call_iat("CreateFontA")
    a.emit(b"\x85\xc0"); a.jne("eals_save_font")
    a.push_imm(17)
    a.call_iat("GetStockObject")
    a.label("eals_save_font")
    a.mov_mem_reg(b"\xa3", "g_hFont")

    a.label("eals_mk_ctrls")
    # Static Label
    a.push_imm(0); a.push_imm(IMAGE_BASE); a.push_imm(0x7700); a.emit(b"\x57")
    a.push_imm(22); a.push_imm(36); a.push_imm(3); a.push_imm(4)
    a.push_imm(0x50000200)
    a.push_imm("s_Label"); a.push_imm("s_STATIC"); a.push_imm(0)
    a.call_iat("CreateWindowExA")
    a.mov_mem_reg(b"\xa3", "g_hSearchLabel")
    a.emit(b"\x89\xc3")
    a.mov_reg_mem(b"\xa1", "g_hFont")
    a.push_imm(1); a.emit(b"\x50"); a.push_imm(0x30); a.emit(b"\x53")
    a.call_iat("SendMessageA")

    # Edit Control
    a.push_imm(0); a.push_imm(IMAGE_BASE); a.push_imm(0x7701); a.emit(b"\x57")
    a.push_imm(22); a.push_imm(100); a.push_imm(3); a.push_imm(42)
    a.push_imm(0x50010080)
    a.push_imm("s_Empty"); a.push_imm("s_EDIT"); a.push_imm(0x200)
    a.call_iat("CreateWindowExA")
    a.mov_mem_reg(b"\xa3", "g_hSearchEdit")
    a.emit(b"\x89\xc3")
    a.mov_reg_mem(b"\xa1", "g_hFont")
    a.push_imm(1); a.emit(b"\x50"); a.push_imm(0x30); a.emit(b"\x53")
    a.call_iat("SendMessageA")
    # Subclass Edit for grey placeholder
    a.push_imm("Edit_WndProc"); a.push_imm(-4); a.emit(b"\x53")
    a.call_iat("SetWindowLongA")
    a.mov_mem_reg(b"\xa3", "g_origEditProc")

    # Clear Button
    a.push_imm(0); a.push_imm(IMAGE_BASE); a.push_imm(0x7702); a.emit(b"\x57")
    a.push_imm(22); a.push_imm(40); a.push_imm(3); a.push_imm(150)
    a.push_imm(0x50010000)
    a.push_imm("s_Clear"); a.push_imm("s_BUTTON"); a.push_imm(0)
    a.call_iat("CreateWindowExA")
    a.mov_mem_reg(b"\xa3", "g_hClearBtn")
    a.emit(b"\x89\xc3")
    a.mov_reg_mem(b"\xa1", "g_hFont")
    a.push_imm(1); a.emit(b"\x50"); a.push_imm(0x30); a.emit(b"\x53")
    a.call_iat("SendMessageA")
    a.push_imm(0); a.emit(b"\x53")
    a.call_iat("EnableWindow")

    # One-shot startup layout sync so initial grid uses actual 5-col client width
    a.mov_reg_mem(b"\xa1", "g_startupSynced")
    a.emit(b"\x85\xc0"); a.jne("eals_layout")
    a.mov_mem_imm("g_startupSynced", 1)
    a.push_imm(0); a.push_imm(30); a.push_imm(0x7711); a.emit(b"\x57")
    a.call_iat("SetTimer")

    a.label("eals_layout")
    a.emit(b"\x8d\x45\xf0\x50\x57")
    a.call_iat("GetClientRect")
    a.emit(b"\x8b\x5d\xf8")
    a.emit(b"\x8b\x75\xfc")

    a.mov_reg_mem(b"\xa1", "g_hSearchLabel")
    a.emit(b"\x85\xc0"); a.je("eals_mv_edit")
    a.push_imm(1); a.push_imm(22); a.push_imm(36); a.push_imm(3); a.push_imm(4); a.emit(b"\x50")
    a.call_iat("MoveWindow")

    a.label("eals_mv_edit")
    a.emit(b"\x89\xd9\x83\xe9\x5a")
    a.emit(b"\x83\xf9\x28\x7d\x05\xb9\x28\x00\x00\x00")
    a.mov_reg_mem(b"\xa1", "g_hSearchEdit")
    a.emit(b"\x85\xc0"); a.je("eals_mv_btn")
    a.push_imm(1); a.push_imm(22); a.emit(b"\x51"); a.push_imm(3); a.push_imm(42); a.emit(b"\x50")
    a.call_iat("MoveWindow")

    a.label("eals_mv_btn")
    a.emit(b"\x89\xd9\x83\xe9\x2c")
    a.emit(b"\x83\xf9\x54\x7d\x05\xb9\x54\x00\x00\x00")
    a.mov_reg_mem(b"\xa1", "g_hClearBtn")
    a.emit(b"\x85\xc0"); a.je("eals_mv_view")
    a.push_imm(1); a.push_imm(22); a.push_imm(40); a.push_imm(3); a.emit(b"\x51"); a.emit(b"\x50")
    a.call_iat("MoveWindow")

    a.label("eals_mv_view")
    a.push_imm(0xe900); a.emit(b"\x57")
    a.call_iat("GetDlgItem")
    a.emit(b"\x85\xc0"); a.je("eals_ret")
    a.mov_mem_reg(b"\xa3", "g_hSymView")
    a.emit(b"\x89\xc3")                          # ebx = hwndView (keep w in edi? no, save w in stack or reload [ebp-8])
    a.mov_reg_mem(b"\xa1", "g_origViewProc")
    a.emit(b"\x85\xc0"); a.jne("eals_pos_view")
    a.push_imm("SymView_WndProc"); a.push_imm(-4); a.emit(b"\x53")
    a.call_iat("SetWindowLongA")
    a.mov_mem_reg(b"\xa3", "g_origViewProc")

    a.label("eals_pos_view")
    a.emit(b"\x89\xf1\x83\xe9\x1c")
    a.emit(b"\x85\xc9\x7d\x02\x31\xc9")
    a.push_imm(0x14)
    a.emit(b"\x51")                              # viewH
    a.emit(b"\xff\x75\xf8")                      # w = rc.right
    a.push_imm(28)
    a.push_imm(0)
    a.push_imm(0)
    a.emit(b"\x53")                              # hwndView
    a.call_iat("SetWindowPos")

    a.label("eals_ret")
    a.emit(b"\x5f\x5e\x5b\x89\xec\x5d\xc3")

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 5b. Hook_SymFrame_OnSize(nType, cx, cy) __thiscall
    # ------------------------------------------------------------
    a.label("Hook_SymFrame_OnSize")
    a.emit(b"\x55\x89\xe5\x53\x56\x89\xce")
    a.emit(b"\xff\x75\x10\xff\x75\x0c\xff\x75\x08")
    a.call_rel(APP["MDIChild_OnSize"])

    a.emit(b"\x89\xf1")
    a.call_rel(APP["SymFrame_GetDoc"])
    a.emit(b"\x85\xc0"); a.je("hsfo_ret")
    a.emit(b"\x8b\x58\x5c\x85\xdb"); a.jle("hsfo_ret")
    a.emit(b"\x89\xd8\xc1\xe0\x05\x01\xd8\xc1\xe0\x04")
    a.emit(b"\x8b\x0d"); a.u32(APP["g_docs"])
    a.emit(b"\x83\x3c\x01\x07"); a.jne("hsfo_ret")

    a.emit(b"\x53\xff\x76\x1c")
    a.call_rel("EnsureAndLayoutSearchBar")
    a.emit(b"\x83\xc4\x08")

    a.label("hsfo_ret")
    a.emit(b"\x5e\x5b\x5d\xc2\x0c\x00")

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 6. Hook_LayoutSym (at 0x511f40: __cdecl(docId, syms, count))
    #    Grouped tree layout when searching!
    # ------------------------------------------------------------
    a.label("Hook_LayoutSym")
    a.emit(b"\x83\x7c\x24\x04\x01"); a.jne("hls_orig")

    a.mov_reg_mem(b"\xa1", "g_hSearchEdit")
    a.emit(b"\x85\xc0"); a.jne("hls_chk_q")
    a.emit(b"\x51\x52")
    a.call_rel(APP["AfxGetThread"])
    a.emit(b"\x85\xc0"); a.je("hls_init_done")
    a.emit(b"\x8b\x10\x89\xc1\xff\x52\x74")
    a.emit(b"\x85\xc0"); a.je("hls_init_done")
    a.emit(b"\x8b\x80\x04\x02\x00\x00")
    a.emit(b"\x85\xc0"); a.je("hls_init_done")
    a.emit(b"\x8b\x48\x04\x85\xc9"); a.je("hls_init_done")
    a.emit(b"\x8b\x11\x56\x89\xce\xff\x52\x60")
    a.emit(b"\x85\xc0"); a.je("hls_init_pop")
    a.emit(b"\x50\x89\xe0\x50\x89\xf1\x8b\x16\xff\x52\x64\x83\xc4\x04")
    a.emit(b"\x85\xc0"); a.je("hls_init_pop")
    a.emit(b"\x8b\x40\x1c\x85\xc0"); a.je("hls_init_pop")
    a.emit(b"\x50"); a.call_iat("GetParent")
    a.emit(b"\x85\xc0"); a.je("hls_init_pop")
    a.push_imm(1); a.emit(b"\x50")
    a.call_rel("EnsureAndLayoutSearchBar")
    a.emit(b"\x83\xc4\x08")
    a.label("hls_init_pop")
    a.emit(b"\x5e")
    a.label("hls_init_done")
    a.emit(b"\x5a\x59")

    a.label("hls_chk_q")
    a.emit(b"\x80\x3d"); a.abs32_to("g_searchBuf"); a.emit(b"\x00")
    a.jne("hls_filter")

    a.label("hls_orig")
    a.emit(b"\x81\xec\x24\x04\x00\x00")
    a.jmp_rel(0x511f46)

    a.label("hls_filter")
    a.emit(b"\x55\x89\xe5")
    # Locals:
    # ebp-4:   wTmp
    # ebp-8:   hTmp
    # ebp-12:  maxW
    # ebp-16:  x
    # ebp-20:  y
    # ebp-24:  maxX
    # ebp-28:  maxY
    # ebp-32:  sh
    # ebp-36:  descr
    # ebp-40:  disp
    # ebp-44:  prevWasFolder
    # ebp-304: pyBuf (260 bytes: ebp-304 .. ebp-45)
    a.emit(b"\x81\xec\x38\x01\x00\x00")          # sub esp, 0x138
    a.emit(b"\x53\x56\x57")

    a.mov_mem_imm("g_matchCount", 0)

    # maxW = g_docs[1].width (fallback) or Doc_GetViewSize(1) >> 10
    a.emit(b"\xa1"); a.u32(APP["g_docs"])
    a.emit(b"\x8b\x80\x1c\x02\x00\x00")
    a.emit(b"\x89\x45\xf4")
    a.emit(b"\x8d\x45\xf8\x50\x8d\x45\xfc\x50")
    a.push_imm(1)
    a.call_rel(APP["Doc_GetViewSize"])
    a.emit(b"\x83\xc4\x0c\x85\xc0"); a.je("hls_chk_w")
    a.emit(b"\x8b\x45\xfc\xc1\xf8\x0a\x89\x45\xf4")
    a.label("hls_chk_w")
    a.emit(b"\x81\x7d\xf4\x88\x00\x00\x00"); a.jge("hls_pass0")
    a.emit(b"\xc7\x45\xf4\x88\x00\x00\x00")

    # Pass 0: mark every symbol [s+8] = 4 (hidden)
    a.label("hls_pass0")
    a.emit(b"\x8b\x75\x0c\x8b\x7d\x10\x85\xff"); a.jle("hls_set_ext")
    a.emit(b"\x89\xf2\x89\xf9")                  # edx = syms, ecx = count
    a.label("hls_p0_loop")
    a.emit(b"\x8b\x02\xc7\x40\x08\x04\x00\x00\x00\x83\xc2\x04\x49")
    a.jne("hls_p0_loop")

    # Pass 1: evaluate components, mark matches + ancestor folder chain = 0
    a.label("hls_p1_loop")
    a.emit(b"\x8b\x1e")                          # ebx = s
    a.emit(b"\xa1"); a.u32(APP["g_keyTbl"])
    a.emit(b"\xff\xb0\x24\x01\x00\x00\x53")
    a.call_rel(APP["Sym_GetAttr"])
    a.emit(b"\x83\xc4\x08\x85\xc0"); a.jne("hls_p1_next")

    a.push_imm(APP["kFolderTab"]); a.emit(b"\x53")
    a.call_rel(APP["Sym_GetAttr"])
    a.emit(b"\x83\xc4\x08\x85\xc0"); a.jne("hls_p1_next")

    # sh & descr
    a.emit(b"\xa1"); a.u32(APP["g_keyTbl"])
    a.emit(b"\xff\xb0\x38\x01\x00\x00\x53")
    a.call_rel(APP["Sym_GetAttr"])
    a.emit(b"\x83\xc4\x08\x89\x45\xe0")          # sh

    a.emit(b"\xa1"); a.u32(APP["g_keyTbl"])
    a.emit(b"\xff\xb0\xdc\x00\x00\x00\x53")
    a.call_rel(APP["Sym_GetAttr"])
    a.emit(b"\x83\xc4\x08\x89\x45\xdc")          # descr

    # disp = sh ? Lang_Translate(sh, descr, g_langId) : 0
    a.emit(b"\xc7\x45\xd8\x00\x00\x00\x00")
    a.emit(b"\x8b\x45\xe0\x85\xc0"); a.je("hls_p1_py")
    a.emit(b"\xff\x35"); a.u32(APP["g_langId"])
    a.emit(b"\xff\x75\xdc\x50")
    a.call_rel(APP["Lang_Translate"])
    a.emit(b"\x83\xc4\x0c\x89\x45\xd8")

    # pySrc = disp ? disp : sh; MakePinyinStr(pySrc, pyBuf, 260)
    a.label("hls_p1_py")
    a.emit(b"\xc6\x85\xd0\xfe\xff\xff\x00")      # pyBuf[0] = 0
    a.emit(b"\x8b\x45\xd8\x85\xc0"); a.jne("hls_p1_mkpy")
    a.emit(b"\x8b\x45\xe0")
    a.label("hls_p1_mkpy")
    a.emit(b"\x85\xc0"); a.je("hls_p1_match")
    a.push_imm(260)
    a.emit(b"\x8d\x8d\xd0\xfe\xff\xff\x51\x50")  # push dst=ebp-0x130, src
    a.call_rel("MakePinyinStr")
    a.emit(b"\x83\xc4\x0c")

    a.label("hls_p1_match")
    a.push_imm("g_searchBuf")
    a.emit(b"\x8d\x8d\xd0\xfe\xff\xff\x51")      # pyBuf
    a.emit(b"\xff\x75\xd8")                      # disp
    a.emit(b"\xff\x75\xe0")                      # sh
    a.call_rel("MatchQueryTokens")
    a.emit(b"\x83\xc4\x10\x85\xc0"); a.je("hls_p1_next")

    # Match! Set [s+8] = 0, increment g_matchCount, walk parent_folder chain
    a.emit(b"\xc7\x43\x08\x00\x00\x00\x00")
    a.emit(b"\xff\x05"); a.abs32_to("g_matchCount")
    a.emit(b"\x89\xd8")                          # eax = cur = s
    a.label("hls_p1_par")
    a.push_imm(APP["kParentFolder"]); a.emit(b"\x50")
    a.call_rel(APP["Sym_GetAttr"])
    a.emit(b"\x83\xc4\x08\x85\xc0"); a.je("hls_p1_next")
    a.emit(b"\xc7\x40\x08\x00\x00\x00\x00")      # [parent+8] = 0
    a.jmp_rel("hls_p1_par")

    a.label("hls_p1_next")
    a.emit(b"\x83\xc6\x04\x4f"); a.jne("hls_p1_loop")

    # Pass 2: lay out all visible items ([s+8] == 0) in tree order!
    a.emit(b"\xc7\x45\xf0\x00\x00\x00\x00")      # x = 0
    a.emit(b"\xc7\x45\xec\x10\x00\x00\x00")      # y = 16
    a.emit(b"\xc7\x45\xd4\x00\x00\x00\x00")      # prevWasFolder = 0
    a.emit(b"\xc7\x45\xe8\x00\x78\x00\x00")      # maxX = 0x7800
    a.emit(b"\xc7\x45\xe4\x00\x78\x00\x00")      # maxY = 0x7800

    a.emit(b"\x8b\x75\x0c\x8b\x7d\x10")          # esi = syms, edi = count
    a.label("hls_p2_loop")
    a.emit(b"\x8b\x1e")                          # ebx = s
    a.emit(b"\x83\x7b\x08\x04"); a.je("hls_p2_next")

    # Is folder?
    a.emit(b"\xa1"); a.u32(APP["g_keyTbl"])
    a.emit(b"\xff\xb0\x24\x01\x00\x00\x53")
    a.call_rel(APP["Sym_GetAttr"])
    a.emit(b"\x83\xc4\x08\x85\xc0"); a.jne("hls_p2_folder")
    a.push_imm(APP["kFolderTab"]); a.emit(b"\x53")
    a.call_rel(APP["Sym_GetAttr"])
    a.emit(b"\x83\xc4\x08\x85\xc0"); a.jne("hls_p2_folder")

    # Component tile: [x, y, x+0x85, y+0x85] << 10
    a.emit(b"\xc7\x45\xd4\x00\x00\x00\x00")      # prevWasFolder = 0
    a.emit(b"\x8b\x45\xf0\x89\xc1\xc1\xe1\x0a\x89\x4b\x0c")
    a.emit(b"\x05\x85\x00\x00\x00\xc1\xe0\x0a\x89\x43\x14")
    a.emit(b"\x3b\x45\xe8\x7e\x03\x89\x45\xe8")

    a.emit(b"\x8b\x45\xec\x89\xc1\xc1\xe1\x0a\x89\x4b\x10")
    a.emit(b"\x05\x85\x00\x00\x00\xc1\xe0\x0a\x89\x43\x18")
    a.emit(b"\x3b\x45\xe4\x7e\x03\x89\x45\xe4")

    a.emit(b"\x8b\x43\x2c\x85\xc0"); a.je("hls_p2_advc")
    a.push_imm(0); a.emit(b"\x50")
    a.call_rel(APP["Sym_UpdateGeo"])
    a.emit(b"\x83\xc4\x08")

    a.label("hls_p2_advc")
    a.emit(b"\x8b\x45\xf0\x05\x88\x00\x00\x00")
    a.emit(b"\x8d\x88\x86\x00\x00\x00\x3b\x4d\xf4"); a.jle("hls_p2_savx")
    a.emit(b"\x31\xc0\x81\x45\xec\x88\x00\x00\x00")
    a.label("hls_p2_savx")
    a.emit(b"\x89\x45\xf0")
    a.jmp_rel("hls_p2_next")

    # Folder header bar
    a.label("hls_p2_folder")
    a.emit(b"\x83\x7d\xf0\x00"); a.jle("hls_p2_f_gap")
    a.emit(b"\xc7\x45\xf0\x00\x00\x00\x00")      # x = 0
    a.emit(b"\x81\x45\xec\x88\x00\x00\x00")      # y += 0x88
    a.label("hls_p2_f_gap")
    a.emit(b"\x83\x7d\xec\x10"); a.jle("hls_p2_f_rect")
    a.emit(b"\x83\x45\xec\x10")                  # y += 16 gap

    a.label("hls_p2_f_rect")
    a.emit(b"\xc7\x45\xd4\x01\x00\x00\x00")      # prevWasFolder = 1
    a.emit(b"\xc7\x43\x0c\x00\x00\x00\x00")      # x1 = 0
    a.emit(b"\x8b\x45\xf4\x83\xe8\x10")          # maxW - 16
    a.emit(b"\x3d\x85\x00\x00\x00"); a.jge("hls_p2_fx2")
    a.emit(b"\xb8\x85\x00\x00\x00")
    a.label("hls_p2_fx2")
    a.emit(b"\xc1\xe0\x0a\x89\x43\x14")          # x2 = (maxW-16)<<10
    a.emit(b"\x8b\x45\xec\x89\xc1\xc1\xe1\x0a\x89\x4b\x10") # y1 = y<<10
    a.emit(b"\x83\xc0\x32\xc1\xe0\x0a\x89\x43\x18") # y2 = (y+50)<<10
    a.emit(b"\x3b\x45\xe4\x7e\x03\x89\x45\xe4")
    a.emit(b"\x83\x45\xec\x34")                  # y += 52

    a.label("hls_p2_next")
    a.emit(b"\x83\xc6\x04\x4f"); a.jne("hls_p2_loop")

    # Stretch folder bar x2 to max(maxX, (maxW-16)<<10) cleanly (matching 0x5124f8)
    a.emit(b"\x8b\x45\xe8\xc1\xf8\x0a\x83\xe8\x10") # (maxX>>10) - 16
    a.emit(b"\x8b\x4d\xf4\x83\xe9\x10\x39\xc8"); a.jge("hls_fx_val")
    a.emit(b"\x89\xc8")
    a.label("hls_fx_val")
    a.emit(b"\x3d\x85\x00\x00\x00"); a.jge("hls_fx_shl")
    a.emit(b"\xb8\x85\x00\x00\x00")
    a.label("hls_fx_shl")
    a.emit(b"\xc1\xe0\x0a\x89\x45\xf4")          # reuse [ebp-12] = folderX2
    a.emit(b"\x8b\x75\x0c\x8b\x7d\x10\x85\xff"); a.jle("hls_set_ext")
    a.label("hls_p3_loop")
    a.emit(b"\x8b\x1e\x83\x7b\x08\x04"); a.je("hls_p3_next")
    a.emit(b"\xa1"); a.u32(APP["g_keyTbl"])
    a.emit(b"\xff\xb0\x24\x01\x00\x00\x53")
    a.call_rel(APP["Sym_GetAttr"])
    a.emit(b"\x83\xc4\x08\x85\xc0"); a.jne("hls_p3_set")
    a.push_imm(APP["kFolderTab"]); a.emit(b"\x53")
    a.call_rel(APP["Sym_GetAttr"])
    a.emit(b"\x83\xc4\x08\x85\xc0"); a.je("hls_p3_next")
    a.label("hls_p3_set")
    a.emit(b"\x8b\x45\xf4\x89\x43\x14")
    a.label("hls_p3_next")
    a.emit(b"\x83\xc6\x04\x4f"); a.jne("hls_p3_loop")

    a.label("hls_set_ext")
    a.emit(b"\xff\x75\xe4\xff\x75\xe8")
    a.push_imm(1)
    a.call_rel(APP["Doc_SetExtent"])
    a.emit(b"\x83\xc4\x0c")

    a.emit(b"\x5f\x5e\x5b\x89\xec\x5d\xc3")

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 6b. Hook_FolderToggle (replaces 0x517790..0x51779a)
    #     No-op while search filter is active so pos.txt isn't overwritten.
    # ------------------------------------------------------------
    a.label("Hook_FolderToggle")
    a.emit(b"\x80\x3d"); a.abs32_to("g_searchBuf"); a.emit(b"\x00")
    a.je("hft_orig")
    a.emit(b"\x31\xc0\xc3")
    a.label("hft_orig")
    a.emit(b"\xb8\xf4\x45\x00\x00")              # mov eax, 0x45f4
    a.call_rel(APP["ChkStk"])                    # call 0x561a60
    a.jmp_rel(0x51779a)

    a.align(16, 0x90)

    # ------------------------------------------------------------
    # 7. Hook_PumpPreTranslate (replaces 0x57b631..0x57b639)
    #    edi = &m_msgCur, esi = CWinApp*
    # ------------------------------------------------------------
    a.label("Hook_PumpPreTranslate")
    a.mov_reg_mem(b"\xa1", "g_hSearchEdit")
    a.emit(b"\x85\xc0"); a.je("hp_orig")

    # Global Ctrl+F focuses search bar from anywhere in the app
    a.emit(b"\x8b\x4f\x04")                      # pMsg->message
    a.emit(b"\x81\xf9\x00\x01\x00\x00"); a.jne("hp_chk_target")
    a.emit(b"\x83\x7f\x08\x46"); a.jne("hp_chk_target") # VK == 'F'
    a.push_imm(0x11)
    a.call_iat("GetKeyState")
    a.emit(b"\x66\x85\xc0"); a.jge("hp_chk_target")
    a.mov_reg_mem(b"\x8b\x0d", "g_hSearchEdit")
    a.emit(b"\x51"); a.call_iat("IsWindow")
    a.emit(b"\x85\xc0"); a.je("hp_chk_target")
    a.mov_reg_mem(b"\x8b\x0d", "g_hSearchEdit")
    a.emit(b"\x51"); a.call_iat("SetFocus")
    a.push_imm(-1); a.push_imm(0); a.push_imm(0xb1) # EM_SETSEL
    a.mov_reg_mem(b"\x8b\x0d", "g_hSearchEdit")
    a.emit(b"\x51"); a.call_iat("SendMessageA")
    a.jmp_rel("hp_swallow")

    a.label("hp_chk_target")
    a.mov_reg_mem(b"\xa1", "g_hSearchEdit")
    a.emit(b"\x39\x07"); a.je("hp_is_edit")
    a.call_iat("GetFocus")
    a.emit(b"\x3b\x05"); a.abs32_to("g_hSearchEdit")
    a.jne("hp_orig")

    a.label("hp_is_edit")
    a.emit(b"\x8b\x47\x04")                      # msg
    a.emit(b"\x3d\x00\x01\x00\x00"); a.jne("hp_chk_kbd")

    a.emit(b"\x8b\x4f\x08")                      # VK
    # VK_RETURN (0x0D) -> immediate search
    a.emit(b"\x83\xf9\x0d"); a.jne("hp_chk_ctrla")
    a.mov_reg_mem(b"\xa1", "g_hSymFrame")
    a.emit(b"\x85\xc0"); a.je("hp_swallow")
    a.push_imm(0x7710); a.emit(b"\x50")
    a.call_iat("KillTimer")
    a.call_rel("ApplySearchFilter")
    a.jmp_rel("hp_swallow")

    # Ctrl+A ('A' = 0x41)
    a.label("hp_chk_ctrla")
    a.emit(b"\x83\xf9\x41"); a.jne("hp_chk_nav")
    a.push_imm(0x11)
    a.call_iat("GetKeyState")
    a.emit(b"\x66\x85\xc0"); a.jge("hp_bypass")
    a.push_imm(-1); a.push_imm(0); a.push_imm(0xb1)
    a.emit(b"\xff\x35"); a.abs32_to("g_hSearchEdit")
    a.call_iat("SendMessageA")
    a.jmp_rel("hp_swallow")

    # Forward Up/Down/PageUp/PageDown to sym_view WM_VSCROLL
    a.label("hp_chk_nav")
    a.emit(b"\x31\xd2")                          # edx = sb_code (-1 sentinel via cmp)
    a.emit(b"\x83\xf9\x26"); a.je("hp_nav_up")   # VK_UP -> SB_LINEUP (0)
    a.emit(b"\x83\xf9\x28"); a.je("hp_nav_dn")   # VK_DOWN -> SB_LINEDOWN (1)
    a.emit(b"\x83\xf9\x21"); a.je("hp_nav_pu")   # VK_PRIOR -> SB_PAGEUP (2)
    a.emit(b"\x83\xf9\x22"); a.je("hp_nav_pd")   # VK_NEXT -> SB_PAGEDOWN (3)
    a.jmp_rel("hp_bypass")

    a.label("hp_nav_up"); a.emit(b"\x31\xd2"); a.jmp_rel("hp_nav_send")
    a.label("hp_nav_dn"); a.emit(b"\xba\x01\x00\x00\x00"); a.jmp_rel("hp_nav_send")
    a.label("hp_nav_pu"); a.emit(b"\xba\x02\x00\x00\x00"); a.jmp_rel("hp_nav_send")
    a.label("hp_nav_pd"); a.emit(b"\xba\x03\x00\x00\x00")
    a.label("hp_nav_send")
    a.mov_reg_mem(b"\xa1", "g_hSymView")
    a.emit(b"\x85\xc0"); a.je("hp_swallow")
    a.push_imm(0); a.emit(b"\x52"); a.push_imm(0x115); a.emit(b"\x50")
    a.call_iat("SendMessageA")
    a.jmp_rel("hp_swallow")

    a.label("hp_chk_kbd")
    # 0x100 <= msg <= 0x108 || msg == 0x10F || (0x281 <= msg <= 0x288)
    a.emit(b"\x3d\x00\x01\x00\x00"); a.jb("hp_orig")
    a.emit(b"\x3d\x08\x01\x00\x00"); a.jbe("hp_bypass")
    a.emit(b"\x3d\x0f\x01\x00\x00"); a.je("hp_bypass")
    a.emit(b"\x3d\x81\x02\x00\x00"); a.jb("hp_orig")
    a.emit(b"\x3d\x88\x02\x00\x00"); a.ja("hp_orig")

    a.label("hp_bypass")
    a.jmp_rel(0x57b63d)

    a.label("hp_swallow")
    a.jmp_rel(0x57b64b)

    a.label("hp_orig")
    a.emit(b"\x8b\x06\x57\x8b\xce\xff\x50\x58")
    a.jmp_rel(0x57b639)

    raw = a.finalize()
    return raw, a.labels


def align_up(v: int, a: int) -> int:
    return (v + a - 1) & ~(a - 1)


def calc_exe_xor30k(buf: bytes) -> int:
    """Mirror fl_sim_p.exe @ 0x41ba60/0x41bb10: XOR all DWORDs in full 30000-byte chunks."""
    acc = 0
    limit = len(buf) - (len(buf) % 0x7530)
    for off in range(0, limit, 0x7530):
        for (val,) in struct.iter_unpack("<I", buf[off:off + 0x7530]):
            acc ^= val
    return acc


def main():
    def sha(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    if os.path.exists(BACKUP_EXE):
        baseline = open(BACKUP_EXE, "rb").read()
        if sha(baseline) != BASELINE_SHA256:
            raise RuntimeError(
                "search baseline checksum mismatch at %s; restore the verified "
                "pre-search backup before building" % BACKUP_EXE
            )
    else:
        target_hash = sha(open(TARGET_EXE, "rb").read()) if os.path.exists(TARGET_EXE) else None
        if target_hash != BASELINE_SHA256:
            raise RuntimeError(
                "pre-search baseline backup is missing and the target is not the "
                "verified pre-search build; provide FLUIDSIM_SEARCH_BACKUP"
            )
        os.makedirs(os.path.dirname(BACKUP_EXE), exist_ok=True)
        shutil.copy2(TARGET_EXE, BACKUP_EXE)
        print("Created verified baseline backup:", BACKUP_EXE)

    data = bytearray(open(BACKUP_EXE, "rb").read())
    assert sha(bytes(data)) == BASELINE_SHA256
    pe = pefile.PE(data=bytes(data), fast_load=True)

    sec_align = pe.OPTIONAL_HEADER.SectionAlignment
    file_align = pe.OPTIONAL_HEADER.FileAlignment
    last = pe.sections[-1]

    new_va = align_up(last.VirtualAddress + last.Misc_VirtualSize, sec_align)
    new_raw = align_up(last.PointerToRawData + last.SizeOfRawData, file_align)
    assert new_raw == len(data), f"unexpected trailing data {len(data)} vs {new_raw}"

    sec_va_abs = IMAGE_BASE + new_va
    code_bytes, labels = build_section_code(sec_va_abs)
    raw_size = align_up(max(len(code_bytes), 0x1000), file_align)
    virt_size = align_up(len(code_bytes), sec_align)
    padded_sec = code_bytes.ljust(raw_size, b"\x00")

    # Sanity-disassemble generated code via Capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    start_code = labels["MakePinyinStr"]
    off_start = start_code - sec_va_abs
    ins_cnt = sum(1 for _ in md.disasm(code_bytes[off_start:], start_code))
    print(f"Section .srch VA={hex(sec_va_abs)} Raw={hex(new_raw)} CodeLen={len(code_bytes)} Insns={ins_cnt}")
    for k in [
        "MakePinyinStr", "MatchGbkCI_Len", "MatchQueryTokens",
        "ApplySearchFilter", "Edit_WndProc", "SymView_WndProc",
        "SymFrame_WndProc", "EnsureAndLayoutSearchBar", "Hook_SymFrame_OnSize",
        "Hook_LayoutSym", "Hook_FolderToggle", "Hook_PumpPreTranslate",
    ]:
        print(f"  {k:24s} = {hex(labels[k])}")

    # 1. Patch tooltip 0x532a38: 6A 00 -> 6A 01
    off_tip = pe.get_offset_from_rva(0x532a38 - IMAGE_BASE)
    assert data[off_tip:off_tip+2] == b"\x6a\x00", data[off_tip:off_tip+2].hex()
    data[off_tip:off_tip+2] = b"\x6a\x01"

    # 2. Patch Hook_SymFrame_OnSize at 0x419500 (0x16 bytes available)
    off_onsize = pe.get_offset_from_rva(0x419500 - IMAGE_BASE)
    assert data[off_onsize:off_onsize+4] == b"\x8b\x44\x24\x0c"
    disp = labels["Hook_SymFrame_OnSize"] - (0x419500 + 5)
    data[off_onsize:off_onsize+22] = (b"\xe9" + struct.pack("<i", disp)).ljust(22, b"\x90")

    # 3. Patch Hook_LayoutSym at 0x511f40 (6 bytes: 81 ec 24 04 00 00)
    off_layout = pe.get_offset_from_rva(0x511f40 - IMAGE_BASE)
    assert data[off_layout:off_layout+6] == b"\x81\xec\x24\x04\x00\x00"
    disp = labels["Hook_LayoutSym"] - (0x511f40 + 5)
    data[off_layout:off_layout+6] = b"\xe9" + struct.pack("<i", disp) + b"\x90"

    # 4. Patch Hook_FolderToggle at 0x517790 (10 bytes: b8 f4 45 00 00 e8 c6 a2 04 00)
    off_fold = pe.get_offset_from_rva(0x517790 - IMAGE_BASE)
    assert data[off_fold:off_fold+10] == b"\xb8\xf4\x45\x00\x00\xe8\xc6\xa2\x04\x00"
    disp = labels["Hook_FolderToggle"] - (0x517790 + 5)
    data[off_fold:off_fold+10] = (b"\xe9" + struct.pack("<i", disp)).ljust(10, b"\x90")

    # 5. Patch Hook_PumpPreTranslate at 0x57b631 (8 bytes: 8b 06 57 8b ce ff 50 58)
    off_pump = pe.get_offset_from_rva(0x57b631 - IMAGE_BASE)
    assert data[off_pump:off_pump+8] == b"\x8b\x06\x57\x8b\xce\xff\x50\x58"
    disp = labels["Hook_PumpPreTranslate"] - (0x57b631 + 5)
    data[off_pump:off_pump+8] = b"\xe9" + struct.pack("<i", disp) + b"\x90\x90\x90"

    # 6. Append PE section header '.srch'
    num_sec = pe.FILE_HEADER.NumberOfSections
    e_lfanew = pe.DOS_HEADER.e_lfanew
    sec_tbl_off = e_lfanew + 4 + 20 + pe.FILE_HEADER.SizeOfOptionalHeader
    new_hdr_off = sec_tbl_off + num_sec * 40
    assert data[new_hdr_off:new_hdr_off+40] == b"\x00" * 40

    sec_hdr = struct.pack(
        "<8sIIIIIIHHI",
        b".srch\x00\x00\x00",
        virt_size,
        new_va,
        raw_size,
        new_raw,
        0, 0, 0, 0,
        0xE0000060,  # CODE | INITIALIZED_DATA | EXECUTE | READ | WRITE
    )
    data[new_hdr_off:new_hdr_off+40] = sec_hdr
    struct.pack_into("<H", data, e_lfanew + 6, num_sec + 1)
    struct.pack_into("<I", data, e_lfanew + 24 + 56, new_va + virt_size)  # SizeOfImage

    out_buf = bytearray(data) + padded_sec
    # 7. Preserve 0x41ba60 self-checksum (0x5f92309b % 1000 == 219) in unused .text zero padding at 0x5a2c50
    # Note: fl_sim_p.exe.before_search_patch already drifted from 0x5f92309b due to earlier font/text edits,
    # so we restore the canonical 0x5f92309b checksum directly rather than matching baseline's drifted XOR.
    target_xor = 0x5F92309B
    off_pad = pe.get_offset_from_rva(0x5a2c50 - IMAGE_BASE)
    assert off_pad % 4 == 0 and off_pad + 4 <= len(out_buf) - (len(out_buf) % 0x7530)
    assert out_buf[off_pad:off_pad + 4] == b"\x00\x00\x00\x00", out_buf[off_pad:off_pad + 4].hex()
    delta = calc_exe_xor30k(bytes(out_buf)) ^ target_xor
    struct.pack_into("<I", out_buf, off_pad, delta)
    assert calc_exe_xor30k(bytes(out_buf)) == target_xor

    out_bytes = bytes(out_buf)
    os.makedirs(os.path.dirname(TARGET_EXE), exist_ok=True)
    with open(TARGET_EXE, "wb") as f:
        f.write(out_bytes)
    print(
        "Successfully built:",
        TARGET_EXE,
        f"size={len(out_bytes)} xor30k=0x{target_xor:08x} sha256={sha(out_bytes)}",
    )


if __name__ == "__main__":
    main()
