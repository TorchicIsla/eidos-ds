# Project Holon Dragon (eidos mod) — source

Personal mod, branch `holon-boss-private` only. HOLON, "the Whole Pokémon",
species #715 (Dragon/Ice). The dragon's art and character belong to Project
Holon / Oukill, used with permission.

The built mod ships inside the APK: `android/app/src/main/assets/mods/holon-boss/`
(listed in `android/app/src/main/assets/mods/files.txt`). This folder is
where it is made from.

## Layout

| Path | What |
|---|---|
| `src/holon.c` | The wasm mod (API v7). Debug switch `HOLON_DEBUG`, gift switch `HOLON_GIFT`, encounter spot `SPOT`. |
| `tools/convert.py`, `nitro.py`, `compose.py`, `otherside.py` | Battle sprites, icon and idle frames from `art/` (needs Kyurem's `a/0/0/4` and `a/0/0/7` members). |
| `tools/eye.py` | The eye (yellow pupil, BW blink on frames 3–4), applied to the built idle files and textures. Run it after `convert.py`. |
| `tools/event.py` | The encounter: a zone's script, objects and text lines (needs the game's `a/0/1/2`, `a/0/5/7`, `a/1/2/5`, `a/0/0/3`). `--list` shows the spots. |
| `tools/footprint.py` | The Pokédex footprint (`a/1/6/7/720`). |
| `tools/narc_members.py` | NARC reader the tools share. |
| `art/` | The source art: 32-frame idle sheets (153×119 a frame), the icon. |
| `backsprite/` | The pinned BW-style back sprite (v7): `make6.py` makes a frame, `anim7.py` the mock-ups, `f7/` the 32 frames. Not in the game. |
| `mapsprite/` | Map-sprite mock-ups: `ow3.py` (side view, 64×64), `front_ow.py` (front try), `story.py` (encounter storyboard). Not in the game. |
| `tests/run.sh` | The mod's tests without the game (fake host + the port's record checks; hide rules in debug and release). |

The scripts were written on a work machine and some still name its paths
(`/home/claude/...`) for their inputs; pass or edit the paths to run them
elsewhere.

## Build the wasm

    clang --target=wasm32 -O2 -ffreestanding -nostdlib -I sdk/api/v7 \
      -Wl,--no-entry -Wl,--export=eidos_mod_start -Wl,--export=eidos_mod_stop \
      -Wl,--export-table -Wl,-z,stack-size=65536 \
      -o android/app/src/main/assets/mods/holon-boss/holon.wasm mods/holon/src/holon.c

Bump `version` in the mod's `eidos_mod.txt` on every change: the APK installs
the bundled mod again only when that file differs.

## The encounter

`python3 tools/event.py <archives> <mod folder> <spot> [level]` with
`SPOT` in `src/holon.c` set to the same spot. Flags it uses (free in the
game: no script, map object or game code touches them):

| Flag | Meaning |
|---|---|
| `0x3F0` | the object's hide flag (the mod sets it as the zone loads) |
| `0x3F1` | Holon caught (set by the script) |
| `0x3F2` | the battle happened (set by the script); cleared at the Hall of Fame if not caught, and in the debug build on coming back to the zone |

## Port tests

`tests/test_sprite_frames.c` (repository root) checks the size and
whole-frame tables the mod uses; `tests/test_mod_export.c` checks that an
imported Pokémon is registered in the Pokédex.
