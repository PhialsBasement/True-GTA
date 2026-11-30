"""Checks for the patch set: the generated XML and payload table match the definitions, every
patched address holds the stock bytes in the game file, no two patches overlap, hooks jump into
their own patch's cave, and no cave reads the execute-only code pages.

Run: python3 tests/test_patches.py   (needs nasm and capstone; the eboot checks are skipped
when the game file is not at EBOOT). Set VIPATCH_XML to VI-Patch's PPSA38500.xml to also check
that no True-GTA patch overlaps a VI-Patch one.
"""
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import generate  # noqa: E402

EBOOT = os.environ.get("EBOOT", "/mnt/models/re/gta6-ps5/eboot.bin")
CODE_FILE_OFFSET = 0x4000        # code segment: vaddr 0 at this file offset in the eboot
CODE_END = 0x8F6C000             # first address after the game's code pages
GROUPS = generate.patches()


def all_lines():
    return [(name, addr, stock, new) for name, _, _, _, lines in GROUPS for addr, stock, new in lines]


def caves(lines):
    return [(addr, new) for addr, stock, new in lines if not any(stock)]


def test_generated_files_are_up_to_date():
    with open(os.path.join(ROOT, "src", "PPSA38500.xml")) as f:
        assert f.read() == generate.xml(GROUPS), "run tools/generate.py"
    with open(os.path.join(ROOT, "src", "patches.h")) as f:
        assert f.read() == generate.header(GROUPS), "run tools/generate.py"


def test_stock_bytes_match_the_game_file():
    if not os.path.exists(EBOOT):
        print("  (skipped: no eboot at %s)" % EBOOT)
        return
    with open(EBOOT, "rb") as f:
        for name, addr, stock, _ in all_lines():
            f.seek(CODE_FILE_OFFSET + addr)
            assert f.read(len(stock)) == stock, "%s: 0x%x" % (name, addr)


def overlapping(ranges):
    ranges = sorted(ranges)
    return [(a, b) for a, b in zip(ranges, ranges[1:]) if a[1] > b[0]]


def test_no_two_patches_overlap():
    ranges = [(addr, addr + len(new), name) for name, addr, _, new in all_lines()]
    assert not overlapping(ranges), overlapping(ranges)


def test_hooks_jump_into_their_own_cave():
    for name, _, _, _, lines in GROUPS:
        group_caves = caves(lines)
        for addr, stock, new in lines:
            if not any(stock):
                continue
            if new[0] == 0xE9:                       # jmp rel32
                target = addr + 5 + struct.unpack("<i", new[1:5])[0]
            elif new[:2] == b"\x0f\x84":             # jz rel32
                target = addr + 6 + struct.unpack("<i", new[2:6])[0]
            else:
                continue
            assert any(c <= target < c + len(code) for c, code in group_caves), "%s: hook 0x%x" % (name, addr)


def test_caves_read_no_memory_in_the_code_pages():
    """PS5 code pages are execute-only: no RIP-relative read or lea may point into them."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    for name, _, _, _, lines in GROUPS:
        for cave, code in caves(lines):
            for i in md.disasm(code, cave):
                if i.mnemonic in ("call", "jmp") or "[" not in i.op_str:
                    continue
                m = re.search(r"\[rip ([+-]) (0x[0-9a-f]+)\]", i.op_str)
                if not m:
                    continue                 # through a register: heap or stack
                target = i.address + i.size + (1 if m.group(1) == "+" else -1) * int(m.group(2), 16)
                assert target >= CODE_END, "%s: reads code page 0x%x at 0x%x" % (name, target, i.address)


def test_no_overlap_with_vi_patch():
    path = os.environ.get("VIPATCH_XML")
    if not path:
        print("  (skipped: set VIPATCH_XML)")
        return
    with open(path) as f:
        vi = [(int(a, 16) - generate.RUNTIME_BASE, len(v) // 2, "VI-Patch")
              for a, v in re.findall(r'Address="(0x[0-9a-fA-F]+)" Value="([0-9a-fA-F]+)"', f.read())]
    ours = [(addr, addr + len(new), name) for name, addr, _, new in all_lines()]
    theirs = [(a, a + n, who) for a, n, who in vi]
    clashes = [(o, t) for o in ours for t in theirs if o[0] < t[1] and t[0] < o[1]]
    assert not clashes, clashes


if __name__ == "__main__":
    failed = 0
    for test_name, fn in sorted(globals().items()):
        if not test_name.startswith("test_"):
            continue
        try:
            fn()
            print("ok", test_name)
        except AssertionError as e:
            failed += 1
            print("FAIL", test_name, e)
    sys.exit(1 if failed else 0)
