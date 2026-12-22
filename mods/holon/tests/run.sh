#!/bin/sh
# The Holon mod's own tests, without the game: the gift and Kyurem
# conversion against a fake host (host.c, stub.c; the port's real record
# checks from sdk/mod_export.c), and the encounter's hide rules (flags.c)
# in the debug and the release build.
#   sh mods/holon/tests/run.sh        (from the repository root)
set -e
E=$(cd "$(dirname "$0")/../../.." && pwd)
T=$(mktemp -d)
cd "$(dirname "$0")"
for dbg in 1 0; do
    sed -E "s/^#define HOLON_DEBUG[[:space:]]+1/#define HOLON_DEBUG $dbg/" ../src/holon.c > "$T/holon_t.c"
    cat >> "$T/holon_t.c" <<'C'
void frame_for_test(void){ frame(); }
int32_t t_route(uint32_t z){ EidosRouteChange e; memset(&e,0,sizeof e); e.zone=(uint16_t)z; return on_route(&e.h); }
int32_t t_cleared(void){ EidosEvent e; memset(&e,0,sizeof e); return on_cleared(&e); }
C
    cc -O1 -w -DDEBUGB=$dbg -I"$E/sdk/api/v7" -I"$E/sdk" -o "$T/run$dbg" host.c "$T/holon_t.c" flags.c \
        "$E/sdk/mod_export.c" stub.c $(cd "$E" && find sdk engine stubs include -name '*.h' -printf "-I$E/%h\n" 2>/dev/null | sort -u)
    echo "== the hide rules, HOLON_DEBUG $dbg"
    "$T/run$dbg" f | tee "$T/out$dbg"
    grep -q "ALL OK" "$T/out$dbg"
done
echo "== a save the placeholder builds gave Kyurem in (it becomes Holon)"
"$T/run1" old | grep -E "species now|dex caught"
echo "== a save with Holon already (the Pokedex catch-up)"
"$T/run1" holon | grep -E "dex caught|Pokedex"
rm -rf "$T"
echo "all passed"
