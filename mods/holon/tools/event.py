"""
event.py -- Holon as a legendary encounter in a zone, the way the game
stages Kyurem in the Giant Chasm: an object on the map, and talking to it
runs a script that plays the cry, shows a line and starts a legendary
battle. Knocked out, it goes away (the script sets GONE_FLAG and takes the
object off the map; the mod sets the object's hide flag from it each time
the zone loads), and the mod brings
it back the way the game brings an uncaught legendary back: at the next
Hall of Fame (in the debug build, also when you come back to the zone).
Caught, it stays gone. The mod (src/holon.c, SPOT) keeps it hidden until
the spot's gate flag is set: on Route 1, the flag that ends the catching
lesson (Holon stands on Professor Juniper's spot); at a legendary's spot,
that legendary's own hide flag (Holon takes its place once it is gone).

Made from the game's own files (the user's extracted archives):
  a/0/1/2  member 0    the zone headers: the zone's script and text files
  a/0/5/7              Kyurem's script (member 468, entry 0) is the
                       template; the copy goes at the end of the zone's
  a/1/2/5              the zone's objects: Holon is added, with Kyurem's
                       object as the template
  a/0/0/3              the zone's texts: Holon's two lines go after its last
Writes into the mod folder:
  a/0/5/7/<script file>, a/1/2/5/<zone>   (whole members)
  a/0/0/3/<text file>.msg                  (the two new lines)

Spots (python3 event.py --list):
  route1        Route 1, zone 317, Juniper's spot            (testing)
  dragonspiral  Dragonspiral Tower roof, zone 213, (16, 11)  after Reshiram/Zekrom
  giantchasm    Giant Chasm, zone 234, (15, 12)              after Kyurem
  relic         Relic Castle depths, zone 182, (16, 4)       after Volcarona

Usage: python3 event.py <archives dir> <mod folder> <spot> [level]
  <archives dir> holds a012.narc, a057.narc, a125.narc, a003.narc
  level: 75 (release); the debug build uses 5 so an early team can test it
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from narc_members import members

SPECIES = 715
BATTLE_FLAGS = 1            # a legendary battle, as Kyurem's
HIDE_FLAG = 0x3F0           # set: the object is not on the map (the mod sets it as the zone loads)
CAUGHT_FLAG = 0x3F1         # set by the script when Holon is caught (Kyurem's is 0x152)
GONE_FLAG = 0x3F2           # set by the script after the battle (knocked out or caught)

# spot: zone, tile, the flag that lets Holon appear (src/holon.c), what it is
SPOTS = {
    'route1':       (317, (0x318, 0x2A8), 0x203, "Route 1, on Professor Juniper's spot after the catching lesson"),
    'dragonspiral': (213, (16, 11), 0x2FE, "Dragonspiral Tower's roof, where Reshiram/Zekrom waits, once it is gone"),
    'giantchasm':   (234, (15, 12), 0x321, "the Giant Chasm, where Kyurem waits, once it is gone"),
    'relic':        (182, (16, 4), 0x32A, "the Relic Castle's depths, where Volcarona waits, once it is gone"),
}

KY_FILE, KY_ZONE = 468, 234
KY_START, KY_END = 0x47, 0x100          # Kyurem's entry 0: the talk script, to the end


def u16(v):
    return struct.pack('<H', v)


def zone_files(a012, zone):
    z = members(open(a012, 'rb').read())[0]
    rec = z[zone * 48:zone * 48 + 48]
    return struct.unpack_from('<H', rec, 6)[0], struct.unpack_from('<H', rec, 10)[0]


def text_lines(a003, text_file):
    """the number of lines in a text file (header: u16 sections, u16 lines)"""
    return struct.unpack_from('<H', members(open(a003, 'rb').read())[text_file], 2)[0]


def holon_script(ky, level, msg_cry, msg_gone):
    """Kyurem's talk script with Holon's numbers"""
    code = bytearray(ky[KY_START:KY_END])

    def patch(at, old, new):
        i = at - KY_START
        assert code[i:i + len(old)] == old, (hex(at), code[i:i + len(old)].hex(), old.hex())
        code[i:i + len(new)] = new
    patch(0x4D, u16(171) + u16(646) + u16(0), u16(171) + u16(SPECIES) + u16(0))      # the cry
    patch(0x53, u16(74) + u16(0) + b'\x01', u16(74) + u16(msg_cry) + b'\x01')       # its line
    patch(0x5E, u16(376) + u16(646) + u16(75) + u16(1),
          u16(376) + u16(SPECIES) + u16(level) + u16(BATTLE_FLAGS))                  # the battle
    patch(0x7D, u16(35) + u16(0x321), u16(35) + u16(GONE_FLAG))                     # gone (the mod hides it)
    patch(0xB3, u16(52) + u16(1) + u16(2), u16(52) + u16(msg_gone) + u16(2))         # it got away
    patch(0xD6, u16(35) + u16(0x152), u16(35) + u16(CAUGHT_FLAG))                   # caught
    # the Giant Chasm's own steps (its story variable, two cave commands): jumps
    # over them, the same length, so every jump in the script keeps its target
    patch(0xDA, u16(40) + u16(0x40D8) + u16(2), u16(30) + struct.pack('<i', 0))
    patch(0xE6, u16(491) + bytes.fromhex('0000100000001e00'), u16(30) + struct.pack('<i', 4) + b'\0' * 4)
    patch(0xF0, u16(491) + bytes.fromhex('0100100000001f00'), u16(30) + struct.pack('<i', 4) + b'\0' * 4)
    return bytes(code)


def add_script(scripts, code):
    """the zone's script file with `code` as a new last entry; its id (from 1)"""
    n = 0
    while struct.unpack_from('<H', scripts, 4 * n)[0] != 0xFD13:
        n += 1
    offsets = [struct.unpack_from('<I', scripts, 4 * k)[0] + 4 for k in range(n)]   # the code moves 4 on
    body = scripts[4 * n:]                                                          # terminator and code
    start = 4 * (n + 1) + len(body)
    offsets.append(start - (4 * n + 4))
    out = b''.join(struct.pack('<I', o) for o in offsets) + body + code
    assert len(out) == len(scripts) + 4 + len(code)
    return out, n + 1


def add_object(ev, ky_ev, script_id, pos):
    """the zone's events with Holon's object added (Kyurem's as the template)"""
    size = struct.unpack_from('<I', ev, 0)[0]
    nf, no, nw, nt = ev[4:8]
    kf = ky_ev[4]
    f = list(struct.unpack_from('<18H', ky_ev, 8 + 20 * kf))
    assert f[1] == 0x79 and f[4] == 0x321 and f[5] == 1, f            # Kyurem's, as read before
    ids = [struct.unpack_from('<H', ev, 8 + 20 * nf + 36 * k)[0] for k in range(no)]
    obj_id = max(ids) + 1 if ids else 0
    f[0], f[4], f[5] = obj_id, HIDE_FLAG, script_id
    f[14], f[15] = pos
    at = 8 + 20 * nf + 36 * no                                          # after the last object
    out = (struct.pack('<I', size + 36) + bytes([nf, no + 1, nw, nt]) +
           ev[8:at] + struct.pack('<18H', *f) + ev[at:])
    return out, obj_id


def build(arc, mod, spot, level):
    zone, pos, gate, what = SPOTS[spot]
    a = lambda n: os.path.join(arc, n + '.narc')
    script_file, text_file = zone_files(a('a012'), zone)
    lines = text_lines(a('a003'), text_file)
    s57 = members(open(a('a057'), 'rb').read())
    e125 = members(open(a('a125'), 'rb').read())
    msg_cry, msg_gone = lines, lines + 1
    script, sid = add_script(s57[script_file], holon_script(s57[KY_FILE], level, msg_cry, msg_gone))
    events, oid = add_object(e125[zone], e125[KY_ZONE], sid, pos)

    def put(rel, data):
        path = os.path.join(mod, *rel.split('/'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'wb').write(data)
    put('a/0/5/7/%d' % script_file, script)
    put('a/1/2/5/%d' % zone, events)
    put('a/0/0/3/%d.msg' % text_file,
        ("# zone %d (%s): Holon's encounter (tools/event.py)\n"
         "%d = Gyaaaoooh!\n"
         "%d = The Pokémon soared off\\ninto the sky.\n" % (zone, spot, msg_cry, msg_gone)).encode('utf-8'))
    return dict(zone=zone, script_file=script_file, script_id=sid, text_file=text_file,
                lines=(msg_cry, msg_gone), object=oid, pos=pos, gate=gate, level=level)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--list':
        for k, (z, p, g, what) in SPOTS.items():
            print('%-13s zone %3d at %s, gate flag 0x%03X: %s' % (k, z, p, g, what))
        sys.exit(0)
    r = build(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 75)
    print('%(zone)d: script file %(script_file)d (Holon is script %(script_id)d), text file %(text_file)d '
          '(lines %(lines)s), object %(object)d at %(pos)s, level %(level)d, gate flag 0x%(gate)03X' % r)
