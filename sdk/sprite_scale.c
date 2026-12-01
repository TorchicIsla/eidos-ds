/*
 * sdk/sprite_scale.c -- a species' battle sprite drawn larger or smaller
 * than the game draws it.
 *
 * The game draws every Pokemon in a 96 x 96 box: the foe's front at its
 * own size, the player's back at twice its size.  A mod that gives a
 * species a bigger picture (a boss) can have it drawn at another size so
 * that it fits the DS's 256 x 192 view: a factor on the game's own size,
 * for the front and for the back.
 *
 * eidos/tables/sprite_scale.txt:  <species> = <front> <back>
 *
 *     646 = 0.82 0.5      # front a little smaller, back at its own pixels
 *
 * Factors are 0.1 to 4.  Later mods win per species.  The table is read
 * the first time a factor is asked for, and again after the mod list
 * changes (bw_limits_apply calls bw_sprite_scale_forget).
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sprite_scale.h"
#include "vfs.h"

#define SCALE_SPECIES_MAX 4096u
#define SCALE_ROWS_MAX    64u

typedef struct {
    u16 species;
    float front, back;
} ScaleRow;

static ScaleRow g_rows[SCALE_ROWS_MAX];
static u32 g_count;
static int g_read;

static void put_row(u32 species, float front, float back)
{
    u32 i;

    for (i = 0; i < g_count; i++) {
        if (g_rows[i].species == species) {
            g_rows[i].front = front;
            g_rows[i].back = back;
            return;
        }
    }
    if (g_count < SCALE_ROWS_MAX) {
        g_rows[g_count].species = (u16)species;
        g_rows[g_count].front = front;
        g_rows[g_count].back = back;
        g_count++;
    }
}

static void read_root(const char *root)
{
    char path[1200], line[256];
    unsigned n = 0;
    FILE *f;

    if (root == NULL || strlen(root) + 40 > sizeof(path)) {
        return;
    }
    sprintf(path, "%s/eidos/tables/sprite_scale.txt", root);
    if ((f = fopen(path, "rb")) == NULL) {
        return;
    }
    while (fgets(line, (int)sizeof(line), f) != NULL) {
        char *hash = strchr(line, '#'), *p = line;
        unsigned long species;
        float front, back;
        char extra;

        n++;
        if (hash != NULL) {
            *hash = '\0';
        }
        while (*p == ' ' || *p == '\t') {
            p++;
        }
        if (*p == '\0' || *p == '\r' || *p == '\n') {
            continue;
        }
        if (sscanf(p, "%lu = %f %f %c", &species, &front, &back, &extra) != 3 ||
            species == 0ul || species >= SCALE_SPECIES_MAX ||
            front < 0.1f || front > 4.0f || back < 0.1f || back > 4.0f) {
            fprintf(stderr, "eidos: %s:%u: expected `<species> = <front 0.1..4> <back 0.1..4>`\n", path, n);
            continue;
        }
        put_row((u32)species, front, back);
    }
    fclose(f);
}

static void read_all(void)
{
    u32 m;

    g_count = 0;
    for (m = 0; m < bw_mod_count(); m++) {
        read_root(bw_mod_root_at(m));
    }
    g_read = 1;
}

float bw_sprite_scale(u32 species, int back)
{
    u32 i;

    if (!g_read) {
        read_all();
    }
    for (i = 0; i < g_count; i++) {
        if (g_rows[i].species == species) {
            return back ? g_rows[i].back : g_rows[i].front;
        }
    }
    return 1.0f;
}

void bw_sprite_scale_forget(void)
{
    g_read = 0;
    g_count = 0;
}
