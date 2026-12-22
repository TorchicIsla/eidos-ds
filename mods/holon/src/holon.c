/*
 * holon.c -- the Project Holon dragon, a secret legendary for Eidos.
 *
 * Holon is a species of its own, #715 (the first id past the game's own;
 * the mod raises limit.species and ships its stats, moves, pictures, cry
 * and Pokedex text).  Instead of an encounter, the mod puts it in the
 * player's party, in the third slot, once per save:
 *
 *   - It waits for a loaded game with at least one Pokemon, out of battle.
 *   - It looks for the dragon it gave before (Holon, marked as a fateful
 *     encounter, with the player's trainer id) in the party and the boxes.
 *     One the placeholder builds gave in Kyurem's place (a fateful Kyurem
 *     with the player's id) becomes Holon where it is, keeping its level,
 *     IVs and nature, with Holon's ability and moves.
 *     That is the "already given" test: nothing is kept in a file of the
 *     mod's own, so a game the player did not save after the gift gets it
 *     again, and a saved one never twice.
 *   - It builds the Pokemon's record itself: the player as its original
 *     trainer (name and id taken from the player's first Pokemon, so it
 *     obeys), level 75, the last four moves Holon learns by level 75 as
 *     the game's own learnset says, random IVs, never shiny.  The port
 *     checks the record and adds it to the party (mon_import); the game
 *     works out its stats (mon_recalc).
 *   - In the third slot: with two Pokemon it lands there.  With three to
 *     five, the ones after the second go to a box and come back after it
 *     (the port applies those moves at the next steps on the field).  With
 *     six, the port puts it in a box.
 *
 * Built for wasm32-freestanding against eidos's sdk/api/v7/eidos_wasm.h.
 */

#include "eidos_wasm.h"

/* ------------------------------------------------------------------ */
/* What a freestanding build needs                                     */
/* ------------------------------------------------------------------ */

void *memset(void *d, int c, size_t n)
{
    unsigned char *p = (unsigned char *)d;

    while (n--) {
        *p++ = (unsigned char)c;
    }
    return d;
}

void *memcpy(void *d, const void *s, size_t n)
{
    unsigned char *p = (unsigned char *)d;
    const unsigned char *q = (const unsigned char *)s;

    while (n--) {
        *p++ = *q++;
    }
    return d;
}

static uint32_t slen(const char *s)
{
    uint32_t n = 0;

    while (s[n] != '\0') {
        n++;
    }
    return n;
}

static void say(const char *s)
{
    eidos_log(s, slen(s));
}

/* What happened, where the player sees it: the mod log, a pop-up, and for
 * a failure the field's own message window (it waits until the player
 * stands still), so a report never depends on reading the log. */
static void report(const char *text, int failed)
{
    say(text);
    (void)eidos_popup("Holon dragon", text, failed ? 3u : 2u);
    if (failed) {
        eidos_message(text);
    }
}

static uint16_t rd16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static uint32_t rd32(const uint8_t *p) { return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24); }
static void wr16(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void wr32(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24); }

/* ------------------------------------------------------------------ */
/* The dragon (placeholder: Holon's data)                             */
/* ------------------------------------------------------------------ */

#define SPECIES      715u       /* Holon */
#define OLD_SPECIES  646u       /* Kyurem, whose place the placeholder took */
/* The debug build (HOLON_DEBUG, on below): level 5 with strong moves, for
 * testing; the real gift is level 75 with its level-up moves. */
#define HOLON_DEBUG  1
#if HOLON_DEBUG
#define LEVEL        5u
/* Blue Flare, Bolt Strike, Ice Beam, Dragon Pulse */
static const uint16_t k_debug_moves[4] = {551u, 550u, 58u, 406u};
#else
#define LEVEL        75u
#endif
#define TARGET_SLOT  2u         /* the third slot */

/* Holon is met in the world now (tools/event.py: an object on Route 1 for
 * testing, a legendary battle at level 75), so the party gift is off; the
 * old saves' Kyurem conversion and the Pokedex catch-up still run. */
#define HOLON_GIFT   0

/* The encounter (tools/event.py; the same SPOT there): the zone Holon
 * stands in and the gate flag that lets it appear there (set: it may), its
 * object's hide flag (set: not on the map; this mod sets it as the zone
 * loads), the flag the script sets after the battle (knocked out or
 * caught) and the one it sets when Holon is caught.
 *   0 route1        Route 1, Juniper's spot: after the catching lesson
 *   1 dragonspiral  Dragonspiral Tower's roof: once Reshiram/Zekrom is gone
 *   2 giantchasm    the Giant Chasm: once Kyurem is gone
 *   3 relic         the Relic Castle's depths: once Volcarona is gone */
#define SPOT          0
#if SPOT == 0
#define EVENT_ZONE    317u
#define GATE_FLAG     0x203u
#elif SPOT == 1
#define EVENT_ZONE    213u
#define GATE_FLAG     0x2FEu
#elif SPOT == 2
#define EVENT_ZONE    234u
#define GATE_FLAG     0x321u
#else
#define EVENT_ZONE    182u
#define GATE_FLAG     0x32Au
#endif
#define HIDE_FLAG     0x3F0u
#define CAUGHT_FLAG   0x3F1u
#define GONE_FLAG     0x3F2u
#define BALL_POKE    4u

/* The record (the game's own, 0xDC bytes; sdk/mod_export.h). */
#define REC_SIZE     0xDCu
#define REC_PID      0x00u
#define REC_FLAGS    0x04u
#define REC_SUM      0x06u
#define REC_BLOCKS   0x08u
#define REC_PARTY    0x88u
#define BLOCK        32u
/* offsets inside the plain blocks (A at 0, B at 32, C at 64, D at 96) */
#define A_SPECIES    0x00u
#define A_ITEM       0x02u
#define A_OTID       0x04u
#define A_EXP        0x08u
#define A_FRIEND     0x0Cu
#define A_ABILITY    0x0Du
#define A_LANGUAGE   0x0Fu
#define B_MOVES      0x20u
#define B_PP         0x28u
#define B_IVS        0x30u
#define B_FORMBYTE   0x38u      /* bit 0 fateful, bit 1 female, bit 2 genderless */
#define B_NATURE     0x39u
#define C_NICKNAME   0x40u
#define C_ORIGIN     0x57u
#define D_OTNAME     0x60u
#define D_METDATE    0x73u
#define D_METLOC     0x78u
#define D_BALL       0x7Bu
#define D_METLEVEL   0x7Cu      /* bit 7: the trainer is female */
#define P_LEVEL      0x04u      /* in the party area */

/* The port's own file form around a record (docs/mod-services.md). */
#define FILE_SIZE    (16u + REC_SIZE)

/* The block order a personality gives (the game's own table): the plain
 * block i is at the stored place k_order[sv][i]. */
static const uint8_t k_order[24][4] = {
    {0,1,2,3},{0,1,3,2},{0,2,1,3},{0,3,1,2},{0,2,3,1},{0,3,2,1},
    {1,0,2,3},{1,0,3,2},{2,0,1,3},{3,0,1,2},{2,0,3,1},{3,0,2,1},
    {1,2,0,3},{1,3,0,2},{2,1,0,3},{3,1,0,2},{2,3,0,1},{3,2,0,1},
    {1,2,3,0},{1,3,2,0},{2,1,3,0},{3,1,2,0},{2,3,1,0},{3,2,1,0}
};

static void xor_area(uint8_t *data, uint32_t size, uint32_t seed)
{
    uint32_t i, s = seed;

    for (i = 0; i + 1 < size; i += 2) {
        uint32_t v;

        s = s * 0x41C64E6Du + 0x6073u;
        v = s >> 16;
        data[i] ^= (uint8_t)v;
        data[i + 1] ^= (uint8_t)(v >> 8);
    }
}

static uint16_t block_sum(const uint8_t *b)
{
    uint32_t i;
    uint16_t sum = 0;

    for (i = 0; i < 4u * BLOCK; i += 2) {
        sum = (uint16_t)(sum + rd16(b + i));
    }
    return sum;
}

static uint32_t crc32(const uint8_t *p, uint32_t n)
{
    uint32_t c = 0xFFFFFFFFu, i, k;

    for (i = 0; i < n; i++) {
        c ^= p[i];
        for (k = 0; k < 8; k++) {
            c = (c >> 1) ^ (0xEDB88320u & (0u - (c & 1u)));
        }
    }
    return ~c;
}

/* ------------------------------------------------------------------ */
/* The state calls, with a reference                                   */
/* ------------------------------------------------------------------ */

#define REF(r) (r).handle, (r).place, (r).side, (r).box, (r).slot

static int party_value(uint32_t slot, uint32_t field, uint32_t *out)
{
    EidosMonRef r;

    if (eidos_party_ref(slot, &r) != 0) {
        return -1;
    }
    return eidos_party_get(REF(r), field, out);
}

static int in_battle(void)
{
    EidosMonRef r;
    uint32_t s;

    if (eidos_battle_wild() >= 0) {
        return 1;       /* 1 wild, 0 a trainer; -1 no battle */
    }

    for (s = 0; s < 6u; s++) {
        if (eidos_battle_ref(0u, s, &r) == 0) {
            return 1;
        }
    }
    return 0;
}

/* The experience a growth group needs for a level (the game's six). */
static uint32_t exp_for(uint32_t group, uint32_t n)
{
    uint64_t c = (uint64_t)n * n * n;

    switch (group) {
    case 1:     /* erratic */
        if (n < 50) return (uint32_t)(c * (100 - n) / 50);
        if (n < 68) return (uint32_t)(c * (150 - n) / 100);
        if (n < 98) return (uint32_t)(c * ((1911 - 10 * n) / 3) / 500);
        return (uint32_t)(c * (160 - n) / 100);
    case 2:     /* fluctuating */
        if (n < 15) return (uint32_t)(c * ((n + 1) / 3 + 24) / 50);
        if (n < 36) return (uint32_t)(c * (n + 14) / 50);
        return (uint32_t)(c * (n / 2 + 32) / 50);
    case 3:     /* medium slow */
        return (uint32_t)(6 * c / 5 - 15ull * n * n + 100ull * n - 140);
    case 4:     /* fast */
        return (uint32_t)(4 * c / 5);
    case 5:     /* slow */
        return (uint32_t)(5 * c / 4);
    default:    /* medium fast */
        return (uint32_t)c;
    }
}

/* The last four moves the species learns by `level`, as the game's own
 * learnset says: each level-up move's own level found by halving, then the
 * four latest (the way a wild Pokemon's moves are filled). */
static uint32_t pick_moves(uint16_t moves[4])
{
#if HOLON_DEBUG
    memcpy(moves, k_debug_moves, sizeof k_debug_moves);
    return 4;
#endif
    uint16_t best[4] = {0, 0, 0, 0};
    uint8_t at[4] = {0, 0, 0, 0};
    uint32_t m, n = 0, i;

    for (m = 1; m < 560u; m++) {
        int32_t r = eidos_species_learns(SPECIES, 0u, m, LEVEL);
        uint32_t lo = 1, hi = LEVEL;

        if (r < 0 || (r & 1) == 0) {
            continue;
        }
        while (lo < hi) {           /* the lowest level it is learned at */
            uint32_t mid = (lo + hi) / 2;
            int32_t q = eidos_species_learns(SPECIES, 0u, m, mid);

            if (q >= 0 && (q & 1)) {
                hi = mid;
            } else {
                lo = mid + 1;
            }
        }
        /* keep the four with the highest levels (later ids win a tie,
         * which keeps the table's own order closest) */
        for (i = 0; i < 4; i++) {
            if (best[i] == 0 || lo >= at[i]) {
                uint32_t k;

                for (k = 3; k > i; k--) {
                    best[k] = best[k - 1];
                    at[k] = at[k - 1];
                }
                best[i] = (uint16_t)m;
                at[i] = (uint8_t)lo;
                break;
            }
        }
    }
    /* the game lists them oldest first */
    for (i = 0; i < 4; i++) {
        if (best[i] != 0) {
            n++;
        }
    }
    for (i = 0; i < 4; i++) {
        moves[i] = i < n ? best[n - 1 - i] : 0;
    }
    return n;
}

/* ------------------------------------------------------------------ */
/* The record                                                          */
/* ------------------------------------------------------------------ */

/* The player's own Pokemon (the first in the party) in the clear: its
 * blocks in A, B, C, D order.  0, or -1. */
static int template_blocks(uint8_t plain[4 * BLOCK], uint32_t *otid)
{
    uint8_t file[FILE_SIZE], rec[REC_SIZE];
    EidosMonRef r;
    uint32_t pid, sv, species, way, i;
    uint16_t flags;

    if (eidos_party_ref(0u, &r) != 0 ||
        eidos_mon_export(REF(r), file, sizeof file) != (int32_t)FILE_SIZE ||
        eidos_party_get(REF(r), EIDOS_MON_FIELD_SPECIES, &species) != 0 ||
        eidos_party_get(REF(r), EIDOS_MON_FIELD_OT_ID, otid) != 0) {
        report("Could not read your first Pokemon (export).", 1);
        return -1;
    }
    memcpy(rec, file + 16, REC_SIZE);
    pid = rd32(rec + REC_PID);
    flags = rd16(rec + REC_FLAGS);
    if ((flags & 2u) == 0) {        /* the box area still masked */
        xor_area(rec + REC_BLOCKS, 4 * BLOCK, rd16(rec + REC_SUM));
    }
    sv = ((pid & 0x3E000u) >> 13) % 24u;
    /* the order, read both ways; the one whose block A holds the species */
    for (way = 0; way < 2; way++) {
        for (i = 0; i < 4; i++) {
            uint32_t from = way == 0 ? k_order[sv][i] : 0;

            if (way == 1) {
                uint32_t k;

                for (k = 0; k < 4; k++) {
                    if (k_order[sv][k] == i) {
                        from = k;
                    }
                }
            }
            memcpy(plain + i * BLOCK, rec + REC_BLOCKS + from * BLOCK, BLOCK);
        }
        if (rd16(plain + A_SPECIES) == species) {
            return 0;
        }
    }
    report("Could not read your first Pokemon (record order).", 1);
    return -1;
}

/* The species' name as the game stores it, by the game's language. */
static void put_name(uint8_t *at, uint32_t language)
{
    static const uint16_t latin[] = {'H', 'o', 'l', 'o', 'n'};
    static const uint16_t kana[] = {0x30AD, 0x30E5, 0x30EC, 0x30E0};
    static const uint16_t hangul[] = {0xD050, 0xB808, 0xBB34};
    const uint16_t *s = latin;
    uint32_t n = 5, i;

    (void)kana; (void)hangul;       /* the mod names it Holon in every language (a/0/0/2/70.msg) */
    (void)language;
    for (i = 0; i < 11u; i++) {
        wr16(at + 2 * i, i < n ? s[i] : (i == n ? 0xFFFFu : 0u));
    }
}

/* The dragon's record in the port's file form, ready for mon_import. */
static int build(uint8_t file[FILE_SIZE])
{
    uint8_t t[4 * BLOCK], rec[REC_SIZE], *b = rec + REC_BLOCKS, *party = rec + REC_PARTY;
    uint16_t moves[4];
    uint32_t otid, pid, growth = 5, ratio = 255, ability = 46, ivs, i, pp, sum;

    if (template_blocks(t, &otid) != 0) {
        return -1;
    }
    if (pick_moves(moves) == 0) {
        report("Holon's level-up moves were not found.", 1);
        return -1;
    }
    (void)eidos_species_value(SPECIES, 23u, &growth);        /* growth group */
    (void)eidos_species_value(SPECIES, 20u, &ratio);         /* gender ratio */
    if (eidos_species_value(SPECIES, 26u, &ability) != 0 || ability == 0u || ability > 164u) {
        ability = 163u;     /* Turboblaze, Holon's (a/0/1/6/715) */
    }
    /* a personality that keeps the blocks in plain order (sv 0) and is
     * never shiny for this trainer */
    for (;;) {
        uint32_t x;

        pid = eidos_rand_next() & ~0x3E000u;
        x = (otid & 0xFFFFu) ^ (otid >> 16) ^ (pid & 0xFFFFu) ^ (pid >> 16);
        if (x >= 8u) {
            break;
        }
    }
    ivs = eidos_rand_next() & 0x3FFFFFFFu;     /* six IVs; not an egg, no nickname */

    memset(rec, 0, sizeof rec);
    wr32(rec + REC_PID, pid);
    /* A */
    wr16(b + A_SPECIES, SPECIES);
    wr16(b + A_ITEM, 0u);
    wr32(b + A_OTID, otid);
    wr32(b + A_EXP, exp_for(growth, LEVEL));
    b[A_FRIEND] = 0u;
    b[A_ABILITY] = (uint8_t)ability;
    b[A_LANGUAGE] = t[A_LANGUAGE];
    /* B */
    for (i = 0; i < 4; i++) {
        wr16(b + B_MOVES + 2 * i, moves[i]);
        pp = 0;
        if (moves[i] != 0) {
            (void)eidos_move_value(moves[i], 5u, &pp);       /* base PP */
        }
        b[B_PP + i] = (uint8_t)pp;
    }
    wr32(b + B_IVS, ivs);
    b[B_FORMBYTE] = 1u;                                       /* fateful: the mod's mark */
    if (ratio == 255u) {
        b[B_FORMBYTE] |= 4u;                                  /* genderless */
    } else if (ratio == 254u || (ratio != 0u && (pid & 0xFFu) < ratio)) {
        b[B_FORMBYTE] |= 2u;                                  /* female */
    }
    b[B_NATURE] = (uint8_t)(pid % 25u);
    /* C */
    put_name(b + C_NICKNAME, t[A_LANGUAGE]);
    b[C_ORIGIN] = t[C_ORIGIN];
    /* D: the player as the original trainer, met today at level 75 */
    memcpy(b + D_OTNAME, t + D_OTNAME, 16);
    memcpy(b + D_METDATE, t + D_METDATE, 3);
    memcpy(b + D_METLOC, t + D_METLOC, 2);
    b[D_BALL] = BALL_POKE;
    b[D_METLEVEL] = (uint8_t)((LEVEL & 0x7Fu) | (t[D_METLEVEL] & 0x80u));
    /* the party area: the level; the game works out the stats */
    party[P_LEVEL] = (uint8_t)LEVEL;

    sum = block_sum(b);
    wr16(rec + REC_SUM, sum);
    wr16(rec + REC_FLAGS, 0u);
    xor_area(b, 4 * BLOCK, sum);
    xor_area(party, REC_SIZE - REC_PARTY, pid);

    wr32(file + 0, 0x4D505742u);        /* "BWPM" */
    wr16(file + 4, 1u);
    wr16(file + 6, 0u);
    wr32(file + 8, REC_SIZE);
    wr32(file + 12, crc32(rec, REC_SIZE));
    memcpy(file + 16, rec, REC_SIZE);
    return 0;
}

/* ------------------------------------------------------------------ */
/* Given before?                                                       */
/* ------------------------------------------------------------------ */

static int is_ours(uint32_t species, uint32_t fateful, uint32_t otid, uint32_t player)
{
    return species == SPECIES && fateful != 0u && otid == player;
}

/* Holon's growth group (slow, 5, when the game does not say). */
static uint32_t growth_group(void)
{
    uint32_t g = 5u;

    (void)eidos_species_value(SPECIES, 23u, &g);
    return g;
}

/* A dragon the placeholder builds gave: a fateful Kyurem with the player's id. */
static int is_old(uint32_t species, uint32_t fateful, uint32_t otid, uint32_t player)
{
    return species == OLD_SPECIES && fateful != 0u && otid == player;
}

/* Holon's ability and its four moves by its level, with their PP. */
static int holon_parts(uint32_t *ability, uint16_t moves[4], uint32_t pp[4])
{
    uint32_t i;

    if (pick_moves(moves) == 0) {
        return -1;
    }
    if (eidos_species_value(SPECIES, 26u, ability) != 0 || *ability == 0u || *ability > 164u) {
        *ability = 163u;
    }
    for (i = 0; i < 4; i++) {
        pp[i] = 0;
        if (moves[i] != 0) {
            (void)eidos_move_value(moves[i], 5u, &pp[i]);
        }
    }
    return 0;
}

/* The placeholder's Kyurem becomes Holon, in the party or a box.  The
 * number changed. */
static uint32_t upgrade_old(uint32_t player)
{
    uint32_t n = eidos_party_count(), s, box, boxes = eidos_box_count(), done = 0, i, hp = 0;
    uint32_t sp, fa, ot, ability, pp[4];
    uint16_t moves[4];
    EidosMonRef r;

    if (holon_parts(&ability, moves, pp) != 0) {
        return 0;
    }
    for (s = 0; s < n; s++) {
        if (eidos_party_ref(s, &r) == 0 &&
            eidos_party_get(REF(r), EIDOS_MON_FIELD_SPECIES, &sp) == 0 &&
            eidos_party_get(REF(r), EIDOS_MON_FIELD_FATEFUL, &fa) == 0 &&
            eidos_party_get(REF(r), EIDOS_MON_FIELD_OT_ID, &ot) == 0 && is_old(sp, fa, ot, player)) {
            (void)eidos_party_set(REF(r), EIDOS_MON_FIELD_SPECIES, SPECIES);
            (void)eidos_party_set(REF(r), EIDOS_MON_FIELD_ABILITY, ability);
#if HOLON_DEBUG
            (void)eidos_party_set(REF(r), EIDOS_MON_FIELD_EXP, exp_for(growth_group(), LEVEL));
#endif
            for (i = 0; i < 4; i++) {
                (void)eidos_party_set(REF(r), EIDOS_MON_FIELD_MOVE1 + i, moves[i]);
                (void)eidos_party_set(REF(r), EIDOS_MON_FIELD_PP1 + i, pp[i]);
            }
            (void)eidos_mon_recalc(REF(r));
            if (eidos_party_get(REF(r), EIDOS_MON_FIELD_MAX_HP, &hp) == 0) {
                (void)eidos_party_set(REF(r), EIDOS_MON_FIELD_HP, hp);
            }
            done++;
        }
    }
    for (box = 0; box < boxes; box++) {
        for (s = 0; s < 30u; s++) {
            if (eidos_box_ref(box, s, &r) == 0 &&
                eidos_box_get(REF(r), EIDOS_MON_FIELD_SPECIES, &sp) == 0 &&
                eidos_box_get(REF(r), EIDOS_MON_FIELD_FATEFUL, &fa) == 0 &&
                eidos_box_get(REF(r), EIDOS_MON_FIELD_OT_ID, &ot) == 0 && is_old(sp, fa, ot, player)) {
                (void)eidos_box_set(REF(r), EIDOS_MON_FIELD_SPECIES, SPECIES);
                (void)eidos_box_set(REF(r), EIDOS_MON_FIELD_ABILITY, ability);
#if HOLON_DEBUG
                (void)eidos_box_set(REF(r), EIDOS_MON_FIELD_EXP, exp_for(growth_group(), LEVEL));
#endif
                for (i = 0; i < 4; i++) {
                    (void)eidos_box_set(REF(r), EIDOS_MON_FIELD_MOVE1 + i, moves[i]);
                    (void)eidos_box_set(REF(r), EIDOS_MON_FIELD_PP1 + i, pp[i]);
                }
                done++;
            }
        }
    }
    return done;
}

/* Holon in the Pokedex: a party Holon of the player's has its species
 * written again, which the port takes as the game takes an evolution (the
 * species registered as caught). For a save the 0.4.2 builds gave or
 * converted Holon in, before the port registered a mod's Pokemon. */
static void dex_catch_up(uint32_t player)
{
    uint32_t n = eidos_party_count(), s, sp, fa, ot;
    EidosMonRef r;

    if (eidos_dex_caught(SPECIES) != 0) {
        return;             /* caught (1), or no game to ask (-1) */
    }
    for (s = 0; s < n; s++) {
        if (eidos_party_ref(s, &r) == 0 &&
            eidos_party_get(REF(r), EIDOS_MON_FIELD_SPECIES, &sp) == 0 &&
            eidos_party_get(REF(r), EIDOS_MON_FIELD_FATEFUL, &fa) == 0 &&
            eidos_party_get(REF(r), EIDOS_MON_FIELD_OT_ID, &ot) == 0 && is_ours(sp, fa, ot, player)) {
            (void)eidos_party_set(REF(r), EIDOS_MON_FIELD_SPECIES, SPECIES);
            report(eidos_dex_caught(SPECIES) == 1 ? "Holon is in your Pokedex." :
                   "Holon could not be added to the Pokedex.", eidos_dex_caught(SPECIES) != 1);
            return;
        }
    }
}

static int given_before(uint32_t player)
{
    uint32_t n = eidos_party_count(), s, box, boxes = eidos_box_count();
    uint32_t sp, fa, ot;
    EidosMonRef r;

    for (s = 0; s < n; s++) {
        if (party_value(s, EIDOS_MON_FIELD_SPECIES, &sp) == 0 &&
            party_value(s, EIDOS_MON_FIELD_FATEFUL, &fa) == 0 &&
            party_value(s, EIDOS_MON_FIELD_OT_ID, &ot) == 0 && is_ours(sp, fa, ot, player)) {
            return 1;
        }
    }
    for (box = 0; box < boxes; box++) {
        for (s = 0; s < 30u; s++) {
            if (eidos_box_ref(box, s, &r) == 0 &&
                eidos_box_get(REF(r), EIDOS_MON_FIELD_SPECIES, &sp) == 0 &&
                eidos_box_get(REF(r), EIDOS_MON_FIELD_FATEFUL, &fa) == 0 &&
                eidos_box_get(REF(r), EIDOS_MON_FIELD_OT_ID, &ot) == 0 && is_ours(sp, fa, ot, player)) {
                return 1;
            }
        }
    }
    return 0;
}

/* ------------------------------------------------------------------ */
/* The steps                                                           */
/* ------------------------------------------------------------------ */

enum { WAIT_GAME, CHECK, MOVING_OUT, MOVING_IN, DONE };

static uint32_t g_step = WAIT_GAME;
static uint32_t g_moved_pid[4], g_moved_n, g_box, g_total;
static uint32_t g_wait, g_tick;

/* A box with `need` free places, or -1. */
static int32_t box_with_room(uint32_t need)
{
    uint32_t box, s, free_n, boxes = eidos_box_count();
    EidosMonRef r;

    for (box = 0; box < boxes; box++) {
        free_n = 0;
        for (s = 0; s < 30u; s++) {
            if (eidos_box_ref(box, s, &r) != 0) {
                free_n++;
            }
        }
        if (free_n >= need) {
            return (int32_t)box;
        }
    }
    return -1;
}

static void give(void)
{
    uint8_t file[FILE_SIZE];
    EidosMonRef r;
    uint32_t before = eidos_party_count(), hp = 0, i;

    if (build(file) != 0) {
        g_step = DONE;
        return;
    }
    if (eidos_mon_import(file, sizeof file, &r) != 0) {
        report("The game refused the dragon (import). Is this the holon-boss-private build?", 1);
        g_step = DONE;
        return;
    }
    if (r.place == EIDOS_MON_PARTY) {
        (void)eidos_mon_recalc(REF(r));
        if (eidos_party_get(REF(r), EIDOS_MON_FIELD_MAX_HP, &hp) == 0) {
            (void)eidos_party_set(REF(r), EIDOS_MON_FIELD_HP, hp);
        }
        eidos_message("Holon joined your party!");
        report("Holon joined your party.", 0);
    } else {
        eidos_message("Holon was sent to a PC box (the party is full).");
        report("Holon went to a PC box (party full).", 0);
        g_step = DONE;
        return;
    }
    say("holon: the dragon is in the party");
    /* the third slot: the ones after the second go out and come back */
    if (before >= 3u && before <= 5u) {
        int32_t box = box_with_room(before - 2u);

        if (box < 0) {
            report("No PC box with room: Holon stays last in the party.", 0);
            g_step = DONE;
            return;
        }
        g_box = (uint32_t)box;
        g_moved_n = 0;
        g_total = before + 1u;
        for (i = TARGET_SLOT; i < before; i++) {
            EidosMonRef m;
            uint32_t pid;

            if (eidos_party_ref(i, &m) == 0 &&
                eidos_party_get(REF(m), EIDOS_MON_FIELD_PERSONALITY, &pid) == 0 &&
                eidos_mon_to_box_n(REF(m), g_box) == 0) {
                g_moved_pid[g_moved_n++] = pid;
            }
        }
        g_wait = 0;
        g_step = g_moved_n > 0 ? MOVING_OUT : DONE;
        return;
    }
    g_step = DONE;
}

static void bring_back(void)
{
    uint32_t k, s, pid;
    EidosMonRef r;

    for (k = 0; k < g_moved_n; k++) {
        for (s = 0; s < 30u; s++) {
            if (eidos_box_ref(g_box, s, &r) == 0 &&
                eidos_box_get(REF(r), EIDOS_MON_FIELD_PERSONALITY, &pid) == 0 &&
                pid == g_moved_pid[k]) {
                (void)eidos_mon_from_box(g_box, s);
                break;
            }
        }
    }
}

static void frame(void)
{
    uint32_t player;

    g_tick++;
    switch (g_step) {
    case WAIT_GAME:
        /* the load events start the check too; this does not rely on them */
        if (g_tick % 30u == 0u && eidos_party_count() > 0u) {
            say("holon: a game with a party is running");
            eidos_message("Holon dragon mod: checking your party.");
            g_step = CHECK;
        }
        return;
    case CHECK:
        if (eidos_party_count() == 0u || in_battle()) {
            return;     /* a new game before the starter, or a battle */
        }
        if (party_value(0u, EIDOS_MON_FIELD_OT_ID, &player) != 0) {
            return;
        }
        if (upgrade_old(player) > 0u) {
            eidos_message("Your Kyurem from the dragon mod's test build is now Holon!");
            report("Your placeholder Kyurem is now Holon.", 0);
        }
        if (given_before(player)) {
            dex_catch_up(player);
            say("holon: already given in this save");
            g_step = DONE;
            return;
        }
#if HOLON_GIFT
        report("Adding Holon to your party...", 0);
        give();
#else
        (void)give;
        g_step = DONE;
#endif
        return;
    case MOVING_OUT:
        /* the port moves them at the next steps on the field */
        if (eidos_party_count() == g_total - g_moved_n) {
            bring_back();
            g_step = MOVING_IN;
        } else if (++g_wait > 60u * 60u * 10u) {
            g_step = DONE;          /* ten minutes without a step: give up */
        }
        return;
    case MOVING_IN:
        if (eidos_party_count() == g_total) {
            say("holon: the dragon is in the third slot");
            g_step = DONE;
        }
        return;
    default:
        return;
    }
}

/* The encounter's object, as the game does a legendary's: after the battle
 * it is gone (the script sets GONE_FLAG); knocked out, it comes back at the
 * next Hall of Fame; caught (CAUGHT_FLAG), it stays gone. It waits for its
 * spot's gate (on Route 1 the end of the catching lesson, as it stands
 * where the professor did; elsewhere the legendary it replaces being gone).
 * In the debug build it also comes back when you come back to the zone, so
 * the battle can be tried again without the Hall of Fame. This runs when
 * the zone is set up, before its objects are placed, and decides the
 * object's hide flag afresh each time. */
static uint32_t flag_on(uint32_t flag)
{
    uint32_t v = 0;

    return eidos_flag(flag, &v) == 0 && v != 0u;
}

static void place_holon(uint32_t zone)
{
    if (zone != EVENT_ZONE) {
        return;
    }
#if HOLON_DEBUG
    if (!flag_on(CAUGHT_FLAG)) {
        (void)eidos_flag_set(GONE_FLAG, 0u);
    }
#endif
    (void)eidos_flag_set(HIDE_FLAG,
                         (!flag_on(GATE_FLAG) || flag_on(GONE_FLAG) || flag_on(CAUGHT_FLAG)) ? 1u : 0u);
}

static int32_t on_route(EidosEvent *e)
{
    place_holon(((EidosRouteChange *)e)->zone);
    return EIDOS_EVENT_CONTINUE;
}

static int32_t on_cleared(EidosEvent *e)
{
    uint32_t caught = 0;

    (void)e;
    if (eidos_flag(CAUGHT_FLAG, &caught) == 0 && caught == 0u) {
        (void)eidos_flag_set(GONE_FLAG, 0u);    /* back after the Hall of Fame */
    }
    return EIDOS_EVENT_CONTINUE;
}

static int32_t on_game(EidosEvent *e)
{
    (void)e;
    if (g_step == WAIT_GAME || g_step == DONE) {
        g_step = CHECK;
    }
    return EIDOS_EVENT_CONTINUE;
}

int32_t eidos_mod_start(void)
{
    eidos_rand_seed(eidos_ticks_ms() ^ 0x484F4C4Full);
    if (eidos_on(EIDOS_EVENT_SAVE_LOAD, (uint32_t)(uintptr_t)on_game) != 0 ||
        eidos_on(EIDOS_EVENT_GAME_NEW, (uint32_t)(uintptr_t)on_game) != 0 ||
        eidos_on(EIDOS_EVENT_ROUTE_CHANGE, (uint32_t)(uintptr_t)on_route) != 0 ||
        eidos_on(EIDOS_EVENT_GAME_CLEARED, (uint32_t)(uintptr_t)on_cleared) != 0) {
        say("holon: could not bind the load events");
        return 1;
    }
    eidos_on_frame((uint32_t)(uintptr_t)frame);
    say("holon: started");
    (void)eidos_popup("Holon dragon", "The mod is loaded.", 2u);
    return 0;
}

void eidos_mod_stop(void)
{
}
