# True-GTA

**Patches that make Grand Theft Auto VI play more like GTA, for PS5.**
`PPSA38500` · `v01.002.001`

Use them with [PS Patch System](https://github.com/illusionyy/ps-patch-system), or with the
**True-GTA payload**. They work alongside [VI-Patch](https://github.com/ZiZc3/VI-Patch): no
True-GTA patch touches the same game code.

---

## Patches

- **Max Criminal Profile** (on by default): sets your criminal profile to Professional.
  Community cheat by ChawalAndDeigh, used unchanged.
- **Low-Good Ending** (on by default): if you killed Mendez, the finale always ends the "low
  good" way, whatever your relationship and temperament: Jason runs, Lucia is arrested and takes
  Danica's deal, and the epilogue follows that path. If you spared Mendez, his deal plays as
  usual. Turn it on before you start the final mission.
- **Story Tools** (on by default): the character you play always has the story tools: key
  cloner, slim jim, dye pack jammer, tracker jammer, cut-off tool and snap gun. Any that are
  missing are added within a few seconds, for Jason and for Lucia.
- **No Advanced Trackers** (on by default): advanced, alarm, military and aircraft trackers are
  never fitted to vehicles, and any vehicle you use that has one gets it taken off, so it stops
  pinging. Basic trackers stay.
- **No Weapon Spread** (off by default): your shots go where the reticle points, however long
  you hold the trigger. Other characters keep their spread.

### How the ending is chosen

The finale script (`billionairefinale`) picks the ending from:

| Input | From |
|---|---|
| Brian or Mendez route | whether you killed or spared Mendez earlier |
| High or low | the Jason and Lucia relationship |
| Good or bad | both Jason's and Lucia's temperament at tier 5 or higher |
| A cutscene variant | a story flag |
| In-mission choices | "Swim For It" / "No Surrender", "Stay Down" / "Defend Jason" |

The Mendez route is decided first and ignores the rest. On the Brian route, low + good takes
the low-good branch. The patch makes the two script commands the finale reads for this answer
"low relationship" and "temperament tier 5" for Jason and Lucia.

---

Use either the XML or the payload, not both.

## Run XML

You need a PS5 with **[PS Patch System](https://github.com/illusionyy/ps-patch-system)** running.

1. Copy `src/PPSA38500.xml` to `/data/user/patches/xml_prospero/`. If you also use VI-Patch's
   XML, copy the `<Metadata>` blocks from this one into it (PS Patch System reads one file per
   game).
2. Turn on the patches you want in PS Patch System.
3. Start the game.

## Run Payload

1. Send `true-gta.elf` with your payload loader, before or after starting the game.
2. It waits until you are in the world, applies the patches that are on, and shows a
   notification listing them.

**Choose your patches** in `/data/true-gta/truegta.txt` (made on the first run): `1` on, `0` off,
then send the payload again.

```
Max Criminal Profile=1
Low-Good Ending=1
No Weapon Spread=0
Story Tools=1
No Advanced Trackers=1
```

The payload only writes where the game still has its original code. If another mod changed
that code first, the patch is skipped and the notification says so.

> **Important:** the patches are made for game version **01.002.001** only.

---

## Build

- Patches are defined in `tools/generate.py`, which writes `src/PPSA38500.xml` and
  `src/patches.h` from the assembly in `src/asm/` (nasm) and the community cheat in `data/`.
- `python3 tests/test_patches.py` checks:
  - the generated files are current;
  - every patched address holds the original bytes of the game file;
  - no patches overlap;
  - hooks land in their own code;
  - no new code reads the PS5's execute-only code pages.

  Set `VIPATCH_XML` to VI-Patch's XML to also check against it.
- Payload: `cd src && make` (needs the [ps5-payload-sdk](https://github.com/ps5-payload-dev/sdk)).

## Credits

- **ChawalAndDeigh**: the Max Criminal Profile cheat (`data/chawalanddeigh.json`).
- The payload's page-table write is adapted from **CheatRunner** (`cr_mdbg.c`, GPL-3.0).
- **[PS Patch System](https://github.com/illusionyy/ps-patch-system)** by illusionyy: the patch
  loader.
- **[VI-Patch](https://github.com/ZiZc3/VI-Patch)** by ZiZc3: the format this project follows.
- Finale research and the other patches: PhialsBasement, from
  [gta6-mnk-mod](https://github.com/PhialsBasement/gta6-mnk-mod).

## License

GPL-3.0 (see `LICENSE`).
