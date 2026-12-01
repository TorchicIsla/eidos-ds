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

/* Read the tables again at the next call (the mod list changed). */
void bw_sprite_scale_forget(void);

#ifdef __cplusplus
}
#endif

#endif
