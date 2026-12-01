"""Builds src/PPSA38500.xml (PS Patch System) and src/patches.h (the payload's table) from the
patch definitions below, so both always carry the same bytes.

Each patch is a list of lines (IDA address, stock bytes, patched bytes). The caves come from
src/asm/*.asm (assembled with nasm) and from the community cheat file in data/; every hook is a
jmp over the hooked function's first instructions.

Usage: python3 tools/generate.py        (needs nasm)
"""
import json
import os
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNTIME_BASE = 0x400000       # PS Patch System addresses = IDA address + the eboot's load base
TITLE_ID, APP_VER = "PPSA38500", "01.002.001"


def assemble(asm_name):
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "cave.bin")
        subprocess.run(["nasm", "-f", "bin", os.path.join(ROOT, "src", "asm", asm_name), "-o", out], check=True)
        with open(out, "rb") as f:
            return f.read()


def jmp_over(at, target, length):
    """jmp rel32 from `at` to `target`, padded with nops to `length` bytes."""
    return b"\xe9" + struct.pack("<i", target - (at + 5)) + b"\x90" * (length - 5)


def jz_to(at, target):
    """jz rel32 (6 bytes) from `at` to `target`."""
    return b"\x0f\x84" + struct.pack("<i", target - (at + 6))


def tracker_patch():
    """No Advanced Trackers: the cave, two prologue hooks and two hooks in the vehicle HUD
    reader (its jz to the advanced-tracker branch, and its 7-byte flag test)."""
    cave, prologue = 0x8F6B5F0, bytes.fromhex("554889e54157")
    add_item, get_item, reader_jz, reader_branch, flag_test = 0x805C550, 0x6DB7E20, 0x2202590, 0x2202BD5, 0x2202573
    code = assemble("no_advanced_tracker.asm")
    return [(cave, bytes(len(code)), code),
            (add_item, prologue, jmp_over(add_item, cave + 0, 6)),
            (get_item, prologue, jmp_over(get_item, cave + 5, 6)),
            (reader_jz, jz_to(reader_jz, reader_branch), jz_to(reader_jz, cave + 10)),
            (flag_test, bytes.fromhex("80bd10ffffff00"), jmp_over(flag_test, cave + 15, 7))]


def cave_patch(cave, asm_name, prologue, hooks):
    """The cave (stock bytes: zeros) and one jmp per hook into its entry slot (cave + offset)."""
    code = assemble(asm_name)
    lines = [(cave, bytes(len(code)), code)]
    lines += [(addr, prologue, jmp_over(addr, cave + slot, len(prologue))) for addr, slot in hooks]
    return lines


def community_patch(file_name, cheat_name):
    """A CheatRunner cheat used unchanged: its memory entries are (offset, on, off)."""
    with open(os.path.join(ROOT, "data", file_name)) as f:
        doc = json.load(f)
    mod = next(m for m in doc["mods"] if m["name"] == cheat_name)
    return [(int(e["offset"], 16), bytes.fromhex(e["off"]), bytes.fromhex(e["on"])) for e in mod["memory"]]


def patches():
    """(name, on by default, author, note, lines) in config order."""
    return [
        ("Max Criminal Profile", 1, "ChawalAndDeigh",
         "Sets your criminal profile to Professional. Community CheatRunner cheat, unchanged.",
         community_patch("chawalanddeigh.json", "Max Criminal Profile")),
        ("Low-Good Ending", 1, "PhialsBasement",
         "If Mendez was killed, the finale always takes the low-good branch: Jason runs, Lucia is "
         "arrested and takes Danica's deal. If Mendez was spared, his deal plays as usual.",
         cave_patch(0x8F6B500, "low_good_ending.asm", bytes.fromhex("554889e55350"),
                    [(0x6CB19C0, 0), (0x6CB1750, 5)])),
        ("No Weapon Spread", 0, "PhialsBasement",
         "Your shots go where the reticle points, at any bloom. Other characters keep their spread.",
         cave_patch(0x8F6B400, "no_spread.asm", bytes.fromhex("554889e54157"),
                    [(0x26F3AE0, 0), (0x26F5310, 5), (0x26F54D0, 10)])),
        ("Story Tools", 1, "PhialsBasement",
         "The character you play always has the key cloner, slim jim, dye pack jammer, tracker "
         "jammer, cut-off tool and snap gun: any of them missing is added within a few seconds, "
         "for Jason and for Lucia.",
         cave_patch(0x8F6B700, "story_tools.asm", bytes.fromhex("554889e54157"), [(0x6AAC730, 0)])),
        ("No Advanced Trackers", 1, "PhialsBasement",
         "Advanced, alarm, military and aircraft trackers are never fitted and are taken off any "
         "vehicle you use, so they stop pinging. Basic trackers stay.",
         tracker_patch()),
    ]


def xml(groups):
    out = ['<?xml version="1.0" encoding="utf-8"?>', "<Patch>", "  <TitleID>", "    <ID>%s</ID>" % TITLE_ID, "  </TitleID>"]
    for name, _, author, note, lines in groups:
        out.append('  <Metadata Title="Grand Theft Auto VI" Name="%s" Note="%s" Author="%s" PatchVer="1.0" '
                   'AppVer="%s" AppElf="eboot.bin">' % (name, note.replace('"', "&quot;"), author, APP_VER))
        out.append("    <PatchList>")
        for addr, _, new in lines:
            out.append('      <Line Type="bytes" Address="0x%08x" Value="%s" />' % (addr + RUNTIME_BASE, new.hex()))
        out.append("    </PatchList>")
        out.append("  </Metadata>")
    out.append("</Patch>")
    return "\n".join(out) + "\n"


def header(groups):
    out = ["/* Generated by tools/generate.py: do not edit. Addresses are eboot offsets",
           " * (runtime address = eboot base + addr). */",
           "struct pline { uint32_t addr; uint32_t n; const char *stock; const char *patched; };",
           "struct pgroup { const char *name; int on_by_default; int n; const struct pline *lines; };"]
    for i, (_, _, _, _, lines) in enumerate(groups):
        out.append("static const struct pline g_lines%d[] = {" % i)
        for addr, stock, new in lines:
            out.append('  {0x%x, %d, "%s", "%s"},' % (addr, len(new), stock.hex(), new.hex()))
        out.append("};")
    out.append("static const struct pgroup g_groups[] = {")
    for i, (name, on, _, _, lines) in enumerate(groups):
        out.append('  {"%s", %d, %d, g_lines%d},' % (name, on, len(lines), i))
    out.append("};")
    out.append("#define GROUP_COUNT %d" % len(groups))
    return "\n".join(out) + "\n"


def main():
    groups = patches()
    for name, _, _, _, lines in groups:
        for addr, stock, new in lines:
            if len(stock) != len(new):
                sys.exit("%s: line 0x%x has stock and patched bytes of different lengths" % (name, addr))
    with open(os.path.join(ROOT, "src", "PPSA38500.xml"), "w") as f:
        f.write(xml(groups))
    with open(os.path.join(ROOT, "src", "patches.h"), "w") as f:
        f.write(header(groups))
    print("wrote src/PPSA38500.xml and src/patches.h: %d patches" % len(groups))


if __name__ == "__main__":
    main()
