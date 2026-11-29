# Future: a custom ending

Goal: an ending where Jason and Lucia go after Senator Camila Fuentes, who sent Mendez's and
Giorgio's men after them in the first place. Realistic once GTA VI is on PC and has a
ScriptHook-style plugin loader; noted here so the groundwork is in one place.

## What is already known

From the finale research (kept locally, not in this repo; the Xbox build's scripts; the PS5's use the same VM
encoding and very likely the same bytecode):

- **The finale's decision.** `billionairefinale` picks the ending from:
  - the Brian/Mendez route (Mendez killed or spared);
  - the relationship (high/low);
  - both temperaments (tier >= 5);
  - a story flag;
  - two in-mission choices.

  the local finale notes has the decision tree with bytecode addresses.
- **What an ending is.** Each ending is one pre-built cutscene bundle: the outcome scene plus its
  whole epilogue (e.g. low-good = `mcs14_low_good`, `mcs19_deal`, then the prison/release
  scenes). The finale picks the bundle; nothing else does. See the local finale notes.
- **The handoff.** Each ending stage sets one of seven ending story flags. The credits script
  plays `friend_files` (Brian route) or `swamp` (Mendez route) and is started by the story flow,
  not by a script.
- **The heist mission** (`billionairepenthouse`) makes no ending choice of its own; it only
  carries the Brian/Mendez route forward. See the local finale notes.
- **Script natives.**
  - Cutscenes are requested by name hash through one "asset request" native.
  - Scripts hand cutscene requests to each other through a global registry keyed by hash.
  - Most mission logic lives in shared library scripts, called as methods.

  See the local finale notes.

## What a custom ending needs

- **A hook point.** At the finale's decision (or right after the Brian-route heist), start our
  mission instead of an ending bundle, and set an ending story flag afterwards so the save stays
  consistent.
- **Mission logic.**
  - On PC: plugin code calling the game's natives (spawn the senator and her guards, blips,
    objectives, combat), as GTA V mods do.
  - On PS5 it would mean writing script VM bytecode, which needs an assembler that gets
    function IDs, classes and page tables right: a much bigger project.
- **Characters.** Confirm Camila Fuentes has a spawnable character model (she is named in
  dialogue; her model is not confirmed).
- **Scenes.** No new animation or voice acting is realistic. Reuse existing animations, ambient
  dialogue and subtitles, or make the ending a gameplay mission rather than a cutscene.

## Sketch: "Deathwish"

At the low-good decision point, the game offers a choice like its other finale prompts ("Stay
Down" / "Defend Jason"): the existing low-good outcome, or **Deathwish**.

Deathwish:
1. The ending cutscene breaks off and the player gets control; cops come rushing in.
2. Objective 1: **Steal a police cruiser.**
3. Objective 2: **Escape the cops.**
4. Objective 3: **Call Cal to track down Senator Fuentes**, which leads into the senator mission.

Pieces it needs:
- A way to run natives from mod code:
  - a ScriptHook-style plugin on PC;
  - on PS5, a cave on a per-frame native that runs queued native calls (the gadget grant uses
    this technique).
- The choice prompt. The finale's own two-option prompt (`F_223be`, options from a list) could
  carry a third option; it needs a text label for "Deathwish".
- Natives to stop the cutscene and end the finale script without its ending flag, set the
  wanted level, read the player's vehicle and model class, and show objective text and track it.
- Showing our own objective text: unknown whether the game can show text that is not in its
  string tables.

### After the call: the hit on Fuentes

5. The mission time-lapse plays (the one the game shows when you arrive before a mission's start
   time), to the time Fuentes is due.
6. A marker at **VDPD** (Vice Dale Police Department). Fuentes waits outside in her protection
   detail's car for Mendez, not knowing he is already dead. Effectively a drive-by.
7. The car is bulletproof (secret service). Objective: **Blow up the vehicle**. Sticky bombs are
   added to the inventory for it.

### Giorgio

8. Objective: **Take down Giorgio**. A waypoint to **VCIA** (the airport).
9. Stop his private jet from taking off and kill him.
10. Escape the cops.
11. The ending credits play.

Extra pieces for this part:
- The time-lapse: find how missions trigger it (likely a shared library function) and call it
  with a target time.
- Spawning: Fuentes (model to confirm), her detail and an armoured car outside VDPD; Giorgio,
  his guards and a private jet at VCIA, with the jet taxiing and taking off on a timer.
- The car's damage settings: immune to bullets, not to explosions.
- Giving sticky bombs (a weapon or inventory add; the gadget grant shows the inventory add path).
- Ending: start the credits script with the Brian-route entry, and set an ending story flag so
  the save stays consistent.
