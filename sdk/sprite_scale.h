/*
 * sdk/sprite_scale.h -- a species' battle sprite drawn larger or smaller
 * than the game draws it (eidos/tables/sprite_scale.txt, docs/game-tables.md).
 */

#ifndef BW_PORT_SPRITE_SCALE_H
#define BW_PORT_SPRITE_SCALE_H

#include "types.h"

#ifdef __cplusplus
extern "C" {
#endif

/* The factor on the game's own size for a species' sprite in battle: the
 * foe's front (back 0) or the player's back (back 1).  1 when no mod gives
 * one. */
float bw_sprite_scale(u32 species, int back);

/* A species' battle sprite as frames of its texture (a mod's idle drawn
 * frame by frame: eidos/tables/sprite_frames.txt).  The bytes of the frame
 * to show at game frame `tick` (the texture's own size, `*size`), or NULL
 * when no mod gives the species frames for that side. */
const u8 *bw_sprite_frame(u32 species, int back, u32 tick, u32 *size);

/* Read the tables again at the next call (the mod list changed). */
void bw_sprite_scale_forget(void);

#ifdef __cplusplus
}
#endif

#endif
