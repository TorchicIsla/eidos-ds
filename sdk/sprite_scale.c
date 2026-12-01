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
 *
 * eidos/tables/sprite_frames.txt:  <species> = <front file> <back file> <ticks>
 *
 *     646 = eidos/sprites/646_front.tex eidos/sprites/646_back.tex 4
 *
 * A species' idle as whole frames of its battle texture, for a picture
 * the game's parts cannot pose (a bend, not a turn): each file is frames of
 * the texture its a/0/0/4 member holds (256 x 128 at 4 bits, 16384 bytes a
 * frame), shown `ticks` game frames each; the paths are the mod's own, from
 * its folder.  sdk/battle_view.c writes the frame into the sprite's texture
 * before the battle draws it.  `-` for a side without frames.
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

#define FRAME_BYTES 16384u          /* 256 x 128 at 4 bits */
#define FRAME_FILE_MAX (FRAME_BYTES * 256u)

typedef struct {
    u16 species;
    u16 ticks;
    u8 *data[2];                    /* front, back */
    u32 frames[2];
    s32 shut[2];                    /* the frame with the eyes shut, or -1 */
} FrameRow;

static FrameRow g_frames[SCALE_ROWS_MAX];
static u32 g_nframes;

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

static u8 *read_file(const char *root, const char *rel, u32 *frames)
{
    char path[1400];
    long size;
    u8 *data;
    FILE *f;

    *frames = 0;
    if (strcmp(rel, "-") == 0 || strstr(rel, "..") != NULL || strlen(root) + strlen(rel) + 2 > sizeof(path)) {
        return NULL;
    }
    sprintf(path, "%s/%s", root, rel);
    if ((f = fopen(path, "rb")) == NULL) {
        fprintf(stderr, "eidos: sprite_frames: %s: not found\n", path);
        return NULL;
    }
    fseek(f, 0, SEEK_END);
    size = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (size < (long)FRAME_BYTES || size > (long)FRAME_FILE_MAX || size % (long)FRAME_BYTES != 0 ||
        (data = (u8 *)malloc((size_t)size)) == NULL) {
        fprintf(stderr, "eidos: sprite_frames: %s: not whole %u-byte frames\n", path, FRAME_BYTES);
        fclose(f);
        return NULL;
    }
    if (fread(data, 1, (size_t)size, f) != (size_t)size) {
        free(data);
        fclose(f);
        return NULL;
    }
    fclose(f);
    *frames = (u32)(size / (long)FRAME_BYTES);
    return data;
}

static void read_frames_root(const char *root)
{
    char path[1200], line[600], front[256], back[256];
    unsigned n = 0;
    FILE *f;

    if (root == NULL || strlen(root) + 40 > sizeof(path)) {
        return;
    }
    sprintf(path, "%s/eidos/tables/sprite_frames.txt", root);
    if ((f = fopen(path, "rb")) == NULL) {
        return;
    }
    while (fgets(line, (int)sizeof(line), f) != NULL) {
        char *hash = strchr(line, '#'), *p = line;
        unsigned long species, ticks;
        long shut_front = -1, shut_back = -1;
        FrameRow row;
        u32 i;
        char extra, *eyes;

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
        /* an optional `eyes=<front frame>,<back frame>` at the end: the frame
         * shown while the game shuts the Pokemon's eyes (asleep) */
        if ((eyes = strstr(p, "eyes=")) != NULL) {
            if (sscanf(eyes, "eyes=%ld,%ld %c", &shut_front, &shut_back, &extra) != 2 ||
                shut_front < -1 || shut_back < -1) {
                fprintf(stderr, "eidos: %s:%u: expected `eyes=<front frame>,<back frame>` (-1 for none)\n", path, n);
                continue;
            }
            *eyes = '\0';
        }
        if (sscanf(p, "%lu = %255s %255s %lu %c", &species, front, back, &ticks, &extra) != 4 ||
            species == 0ul || species >= SCALE_SPECIES_MAX || ticks == 0ul || ticks > 600ul) {
            fprintf(stderr, "eidos: %s:%u: expected `<species> = <front file> <back file> <ticks 1..600> [eyes=<front frame>,<back frame>]`\n", path, n);
            continue;
        }
        memset(&row, 0, sizeof row);
        row.species = (u16)species;
        row.ticks = (u16)ticks;
        row.data[0] = read_file(root, front, &row.frames[0]);
        row.data[1] = read_file(root, back, &row.frames[1]);
        row.shut[0] = (s32)shut_front;
        row.shut[1] = (s32)shut_back;
        for (i = 0; i < g_nframes; i++) {       /* a later mod wins */
            if (g_frames[i].species == row.species) {
                free(g_frames[i].data[0]);
                free(g_frames[i].data[1]);
                g_frames[i] = row;
                break;
            }
        }
        if (i == g_nframes) {
            if (g_nframes < SCALE_ROWS_MAX) {
                g_frames[g_nframes++] = row;
            } else {
                free(row.data[0]);
                free(row.data[1]);
            }
        }
    }
    fclose(f);
}

static void read_all(void)
{
    u32 m;

    g_count = 0;
    for (m = 0; m < bw_mod_count(); m++) {
        read_root(bw_mod_root_at(m));
        read_frames_root(bw_mod_root_at(m));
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

const u8 *bw_sprite_frame(u32 species, int back, u32 tick, int eyes_shut, u32 *size)
{
    u32 i, side = back ? 1u : 0u;

    if (!g_read) {
        read_all();
    }
    for (i = 0; i < g_nframes; i++) {
        if (g_frames[i].species == species && g_frames[i].data[side] != NULL) {
            u32 k = (tick / g_frames[i].ticks) % g_frames[i].frames[side];

            if (eyes_shut && g_frames[i].shut[side] >= 0 &&
                (u32)g_frames[i].shut[side] < g_frames[i].frames[side]) {
                k = (u32)g_frames[i].shut[side];
            }

            if (size != NULL) {
                *size = FRAME_BYTES;
            }
            return g_frames[i].data[side] + (size_t)k * FRAME_BYTES;
        }
    }
    return NULL;
}

void bw_sprite_scale_forget(void)
{
    u32 i;

    for (i = 0; i < g_nframes; i++) {
        free(g_frames[i].data[0]);
        free(g_frames[i].data[1]);
    }
    g_nframes = 0;
    g_read = 0;
    g_count = 0;
}
