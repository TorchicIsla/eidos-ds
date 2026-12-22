/*
 * test_sprite_frames.c -- a mod's battle sprite sizes and whole-frame idles
 * (sdk/sprite_scale.c; eidos/tables/sprite_scale.txt and sprite_frames.txt,
 * docs/game-tables.md).
 *
 * The test writes two mods' tables and frame files into a folder of its own
 * and answers the mod list itself (bw_mod_count, bw_mod_root_at), so it
 * needs neither the game nor the eidos library. It checks:
 *   - the size table: a species' front and back factors, 1 for any other,
 *     a bad line skipped, a later mod winning;
 *   - the frames table: the frame shown at a tick (`ticks` game frames
 *     each, looping), each side its own file, `-` for none, the `eyes=`
 *     frame while the eyes are shut, a file not made of whole frames
 *     refused;
 *   - bw_sprite_scale_forget: the tables read again.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

#include "sprite_scale.h"
#include "vfs.h"

#define FRAME 16384u

static const char *g_roots[2];
static unsigned g_nroots;

u32 bw_mod_count(void) { return g_nroots; }
const char *bw_mod_root_at(u32 i) { return i < g_nroots ? g_roots[i] : NULL; }

static int g_fail, g_checks;
#define CHECK(what, cond) do { g_checks++; if (!(cond)) { g_fail++; printf("FAIL %s\n", what); } \
                               else { printf("ok   %s\n", what); } } while (0)

static void put(const char *root, const char *rel, const void *data, size_t n)
{
    char path[512], dir[512], *p;
    FILE *f;

    snprintf(path, sizeof path, "%s/%s", root, rel);
    snprintf(dir, sizeof dir, "%s", path);
    for (p = dir + 1; *p != '\0'; p++) {
        if (*p == '/') {
            *p = '\0';
            mkdir(dir, 0755);
            *p = '/';
        }
    }
    f = fopen(path, "wb");
    if (f == NULL) {
        perror(path);
        exit(2);
    }
    fwrite(data, 1, n, f);
    fclose(f);
}

static void put_text(const char *root, const char *rel, const char *text)
{
    put(root, rel, text, strlen(text));
}

/* `count` frames, frame k filled with the byte k + base */
static void put_frames(const char *root, const char *rel, unsigned count, unsigned base)
{
    unsigned char *d = malloc((size_t)count * FRAME);
    unsigned k;

    for (k = 0; k < count; k++) {
        memset(d + (size_t)k * FRAME, (int)(k + base), FRAME);
    }
    put(root, rel, d, (size_t)count * FRAME);
    free(d);
}

/* the frame shown, as the byte it is filled with; -1 for none */
static int shown(u32 species, int back, u32 tick, int shut)
{
    u32 size = 0;
    const u8 *p = bw_sprite_frame(species, back, tick, shut, &size);

    if (p == NULL) {
        return -1;
    }
    return size == FRAME ? p[0] : -2;
}

int main(void)
{
    char a[256], b[256];
    const char *tmp = getenv("TMPDIR");

    snprintf(a, sizeof a, "%s/eidos_sprite_frames_a", tmp != NULL ? tmp : "/tmp");
    snprintf(b, sizeof b, "%s/eidos_sprite_frames_b", tmp != NULL ? tmp : "/tmp");

    /* mod A: Holon's lines, a bad one, another species */
    put_text(a, "eidos/tables/sprite_scale.txt",
             "# sizes\n"
             "715 = 0.82 0.5\n"
             "716 = 9 9\n"                       /* out of range: skipped */
             "717 = 1.5 2\n");
    put_frames(a, "eidos/sprites/715_front.tex", 32, 0);
    put_frames(a, "eidos/sprites/715_back.tex", 32, 100);
    put_frames(a, "eidos/sprites/717_front.tex", 4, 200);
    put(a, "eidos/sprites/bad.tex", "not frames", 10);
    put_text(a, "eidos/tables/sprite_frames.txt",
             "715 = eidos/sprites/715_front.tex eidos/sprites/715_back.tex 4 eyes=3,3\n"
             "717 = eidos/sprites/717_front.tex - 2\n"
             "718 = eidos/sprites/bad.tex - 2\n");
    g_roots[0] = a;
    g_nroots = 1;

    printf("sizes\n");
    CHECK("715's front factor", bw_sprite_scale(715, 0) == 0.82f);
    CHECK("715's back factor", bw_sprite_scale(715, 1) == 0.5f);
    CHECK("a species without a line: 1", bw_sprite_scale(25, 0) == 1.0f);
    CHECK("a line out of range is skipped", bw_sprite_scale(716, 0) == 1.0f);

    printf("frames\n");
    CHECK("tick 0: frame 0", shown(715, 0, 0, 0) == 0);
    CHECK("tick 3: still frame 0 (4 ticks a frame)", shown(715, 0, 3, 0) == 0);
    CHECK("tick 4: frame 1", shown(715, 0, 4, 0) == 1);
    CHECK("tick 127: frame 31", shown(715, 0, 127, 0) == 31);
    CHECK("tick 128: back to frame 0", shown(715, 0, 128, 0) == 0);
    CHECK("the back plays its own file", shown(715, 1, 8, 0) == 102);
    CHECK("eyes shut: the eyes= frame (front)", shown(715, 0, 40, 1) == 3);
    CHECK("eyes shut: the eyes= frame (back)", shown(715, 1, 40, 1) == 103);
    CHECK("eyes shut without eyes=: the idle goes on", shown(717, 0, 2, 1) == 201);
    CHECK("a side given as -: no frames", shown(717, 1, 0, 0) == -1);
    CHECK("a file not of whole frames: refused", shown(718, 0, 0, 0) == -1);
    CHECK("a species without a line: no frames", shown(25, 0, 0, 0) == -1);

    printf("a later mod wins\n");
    put_text(b, "eidos/tables/sprite_scale.txt", "715 = 1.0 1.0\n");
    put_frames(b, "eidos/sprites/715_front.tex", 2, 50);
    put_text(b, "eidos/tables/sprite_frames.txt", "715 = eidos/sprites/715_front.tex - 1\n");
    g_roots[1] = b;
    g_nroots = 2;
    CHECK("before forget: the tables as read", bw_sprite_scale(715, 1) == 0.5f);
    bw_sprite_scale_forget();
    CHECK("after forget: the later mod's size", bw_sprite_scale(715, 1) == 1.0f);
    CHECK("after forget: the later mod's frames", shown(715, 0, 1, 0) == 51);
    CHECK("after forget: its back has none", shown(715, 1, 0, 0) == -1);
    CHECK("the earlier mod's other species kept", bw_sprite_scale(717, 1) == 2.0f);

    bw_sprite_scale_forget();
    printf("%d checks, %d failed\n", g_checks, g_fail);
    return g_fail != 0;
}
