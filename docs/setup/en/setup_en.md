# Multiworld Setup Guide

## Required Software

- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.1 or later
- Spyro Reignited Trilogy (PC, Steam)
- The Reignited AP client bundle from the project's
  [releases](https://github.com/THarrisonDev/reignited-ap/releases) page: the
  UE4SS mod `srt_bridge`, the save scanner `srtap_checkd`, and the launcher (see
  `INSTALL.md`).

## Installation

1. Install Archipelago.
2. Add the world to your Archipelago installation:
   - **In the launcher:** click **Install APWorld** and select
     `reignited.apworld`; dragging the file onto the launcher also works.
     If the launcher reports the world is already loaded, restart it.
   - **By hand:** copy it into your installation's `custom_worlds` folder —
     for the Linux AppImage that is `~/.local/share/Archipelago/worlds`.
   Double-clicking the file only works where `.apworld` files are associated
   with the launcher. Keep the file name as `reignited.apworld`: Archipelago
   imports a world under its file name, so a renamed copy does not load.
   Remove any older build of this project (`spyro_reignited.apworld`, or a
   dated `reignited_<version>.apworld`) first: it declares the same game
   "Spyro Reignited Trilogy", and Archipelago only loads one of them.
3. Generate a game as normal: create a YAML via the Launcher's "Generate Template Options",
   edit your settings, place it in the `players` folder, and run Generate.
4. Host the output on archipelago.gg or locally.

## YAML example

```yaml
name: YourName
game: Spyro Reignited Trilogy
Spyro Reignited Trilogy:
  progression_balancing: '50'
  accessibility: full
  included_games: ['Spyro 1']
  required_games: ['Spyro 1']
  open_world: 'false'
  guidebook_fast_travel: 'false'
  spyro1_goal: gnasty
  spyro1_balloonist_gates: vanilla
  spyro1_dragon_shuffle: dragonsanity
  spyro1_egg_shuffle: 'true'
  spyro1_enable_gem_checks: 'true'
  spyro1_enable_flight_checks: 'true'
  enable_filler_extra_lives: 'true'
```

Per-game options carry the game's prefix (`spyro1_…`); filler, trap and DeathLink
options apply to the whole slot.

## Connecting

1. Download and extract the client bundle from the project's releases.
2. Run `install.bat` (Windows) or `install.sh` (Linux / Proton) to install the
   mod, the save scanner, and UE4SS. On Linux, launch the game once from Steam
   first if it has never been run, so Steam creates the Proton prefix; the
   installer tells you if that step is still missing.
3. Open the launcher, enter the server address and your slot name, and click
   **Save & launch game**. The mod connects once you are actually playing, reads
   dragon/egg/gem state from the game, and syncs with the server.
4. Keep the launcher page open to watch checks you send and items you receive.

## Optional — Universal Tracker

Universal Tracker v0.3.3 or later tracks this slot without a YAML. When you
connect to a seed, the tracker regenerates it from the seed's slot data, so the
locations, options and balloonist gate numbers it shows match the seed itself.

## Game changes

- Items you find in-game are sent to the multiworld: freeing a dragon, catching an egg
  thief, gem percentage milestones, clearing a flight level's 4 target sets, skill points.
  Level completions and boss defeats are tracked as progress.
- Items you receive are shown by the client overlay. Depending on client capability,
  some may have in-game effects (extra lives, colors, modes).
- Homeworld gates behave per your `spyro1_balloonist_gates` option: vanilla
  thresholds, or shuffled (experimental) thresholds; see the options reference
  in the game info page.
- `open_world: 'true'` frees travel between the homeworlds through the in-game
  Guide Book: the client marks every homeworld visited, so the book lists each
  world and its own travel moves you there. Level portals keep their own
  conditions (vanilla, or Level Locks keys, which combine with this option),
  abilities still matter, and the bonus levels keep their requirements. Open
  World also turns on `guidebook_fast_travel`.
- `guidebook_fast_travel: 'true'` makes each received Level Lock key list its
  level and homeworld in the in-game Guide Book, so the book can jump straight
  to that level (no run back) or to a hub you have not reached yet. The ending
  levels (Gnasty Gnorc / Gnasty's Loot, Ripto's Arena, Sorceress Lair / Super
  Bonus Round) reveal only their homeworld, so their gates still apply. It is
  off by default; without it (and without Open World) keys only unlock their
  own level portal and the homeworld gates still apply.
- `exclude_flight_and_speedways: 'true'` prevents every check in Spyro 1's
  5 flight levels and Spyro 2/3's speedway levels from holding important items,
  so those levels can be skipped. It is the one-flag equivalent of adding those
  locations to Archipelago's Excluded Locations.

## Known limitations

- PC (Steam) only: the client runs inside the game via UE4SS. There is no
  emulator support.
- Item effects (extra lives, colors, modes, traps) and DeathLink require the
  UE4SS mod client; with it they are live in-game.
- Gnasty's Loot goal requires collecting every dragon and egg plus 12,000 gems —
  expect a long game.
- The *All Dragons* goal is reported complete when Gnasty Gnorc is defeated; the
  80-dragon requirement is enforced at generation, not by the in-game client.
