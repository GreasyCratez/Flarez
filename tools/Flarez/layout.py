"""Flarez as the drone machine it follows: matte cream, black print, knobs above, joystick, touch plates and six
drone buttons along the bottom of every page. Each knob column is one Q-Link column. The cap colour says the block:
black drone tunings and pan, blue Volt and noise, green oscillators, orange filter / effects / master,
red LFO / stick / sequencer, grey volume. Parameter ids are tools/spec.py's."""
INK, CREAM = (22, 20, 18), (240, 232, 216)
RED = (190, 44, 34)
CAPS = dict(teal=(0, 110, 150), green=(52, 140, 60), orange=(232, 114, 22), red=(196, 40, 30), black=(34, 34, 36), grey=(176, 176, 170))
THEME = dict(ink=INK, soft=(76, 68, 58), line=(48, 42, 36), field=(255, 252, 244, 40), tabtext=CREAM,
             colours=dict(ink=INK, red=RED, **{k: INK for k in ('teal', 'green', 'orange', 'black', 'grey')}), badge=["ink", "red"],
             wordmark=("black", 30, 4), warm=(245, 238, 222),
             read=dict(teal=(0, 72, 104), green=(16, 82, 34), orange=(146, 58, 0), red=(156, 24, 18), black=(22, 20, 18), grey=(22, 20, 18)),
             focus=(196, 52, 40), pointer=(252, 250, 244), back="ffd9cfbd")
MATERIALS = dict(panel=(253, 246, 232), knob=(20, 19, 19), cap=(30, 30, 30), collar=(60, 60, 60), rim=(52, 46, 40),
                 caps=CAPS, wood=((38, 20, 11), (74, 42, 24), (112, 68, 40)), glass=(0.0022, 0.0020, 0.0018))
BIPOLAR = {"tunea", "tuneb", "modl", "modr", "xamt", "yamt", "zamt"} | {"pt%d" % i for i in range(1, 13)} | {
    "pan_" + c for c in ("d1", "d2", "n3", "va", "vb", "d4", "d5", "n6")}
MENU = {"src1", "src2", "src4", "src5", "wavea", "waveb", "octa", "octb", "mscl", "mscr", "pgl", "pgr", "xsrc", "ysrc", "zsrc",
        "ssync", "seqto", "snap", "root", "ndiv"} - {"ndiv"}


# settings that are not knobs: lamp buttons (off / on), two-way toggles, three-position switches
BUTTONS = {"hold1", "hold2", "hold4", "hold5", "nhold3", "nhold6", "hlda", "hldb", "loopa", "loopb", "nfm3", "nfm6", "nam3", "nam6",
           "link", "latch", "g1", "g2", "g3", "g4", "g5"}
TOGGLES = {"nx103", "nx106", "nrng3", "nrng6", "typl", "typr", "plates"}
THREE = {"lmula", "lmulb", "stages"} | {"md%d_%d" % (k, i) for k in (1, 2, 4, 5) for i in range(1, 6)}
SWITCHES = BUTTONS | TOGGLES | THREE


def key_colours(k, on):
    """(body, lettering) of a key"""
    return {"plate": ((40, 40, 42), CREAM), "drone": ((255, 150, 40), INK) if on else ((46, 46, 49), CREAM),
            "stop": ((255, 70, 50) if on else (206, 40, 32), CREAM)}[k["kind"]]


def col(title, colour, items):
    """every item gets the knob colour of its block unless it names its own"""
    out = []
    for it in items:
        o = dict(it[2]) if len(it) > 2 else {}
        o.setdefault("c", colour)
        o.setdefault("size", 26)
        out.append((it[0], it[1], o))
    return (title, "ink", out)


def drone(k, key, tab):
    n = lambda i: "md%d_%d" % (k, i)
    t = lambda i: "tn%d_%d" % (k, i)
    return dict(id="DRONE %d" % k, key=key, tab=tab, sub="five free saws, each with its own tuning", w=240, cols=[
        col("TUNE", "black", [(t(i), "TUNE %d" % i) for i in range(1, 5)]),
        col("SAWS", "black", [(n(i), "SAW %d" % i) for i in range(1, 5)]),
        col("FIFTH + VOLT", "black", [(t(5), "TUNE 5"), (n(5), "SAW 5"), ("volt%d" % k, "VOLT", dict(c="teal")), ("hold%d" % k, "HOLD")]),
        col("SHAPE", "black", [("att%d" % k, "ATTACK"), ("rel%d" % k, "RELEASE"), ("lamt%d" % k, "LIGHT"), ("src%d" % k, "FROM")])],
        frames=[((1024, 48, 1248, 353), "VOICE %d" % k, "ink")], voice=k)


def noise(k, tab):
    p = lambda s: "%s%d" % (s, k)
    return dict(id="NOISE %d" % k, key=3, tab=tab, sub="a slow square bends an audio square", cols=[
        col("SQUARE", "teal", [(p("nrate"), "RATE", J), (p("nx10"), "SPEED"), (p("ndep"), "DEPTH", J), (p("ndiv"), "DIVIDER", J)]),
        col("AUDIO", "teal", [(p("npit"), "PITCH", J), (p("nrng"), "RANGE"), (p("nnz"), "NOISE", J), (p("nfm"), "FM")]),
        col("SHAPE", "black", [(p("nam"), "AM"), (p("natt"), "ATTACK", J), (p("nrel"), "RELEASE", J), (p("nhold"), "HOLD")]),
        col("IN MIX", "black", [("pan_n%d" % k, "PAN"), ("lvl_n%d" % k, "VOLUME", dict(c="grey"))])])


def osc(o, tab):
    u = o.upper()
    p = lambda s: s + o
    return dict(id="OSC " + u, key=4, tab=tab, sub="A plays the low note, B the high one", cols=[
        col("TONE " + u, "green", [(p("wave"), "WAVE", J), (p("oct"), "OCTAVE", J), (p("tune"), "TUNE", J), (p("sub"), "SUB", J)]),
        col("SHAPE", "green", [(p("pw"), "WIDTH", J), (p("pwm"), "PWM LFO B", J), ("fm", "FM A>B", J), ("glide", "GLIDE", J)]),
        col("ENVELOPE " + u, "green", [(p("atk"), "ATTACK"), (p("dec"), "DECAY"), (p("sus"), "SUSTAIN"), (p("rls"), "RELEASE")]),
        col("RUN + MIX", "green", [(p("hld"), "HOLD"), (p("loop"), "LOOP"), ("pan_v" + o, "PAN", dict(c="black")), ("lvl_v" + o, "VOLUME", dict(c="grey"))])])


J = dict(jack=True)
D = dict(room=74)                                      # room for a white disc right of the value
CH = [("d1", "DRONE 1"), ("d2", "DRONE 2"), ("n3", "NOISE 3"), ("va", "OSC A"), ("vb", "OSC B"), ("d4", "DRONE 4"), ("d5", "DRONE 5"), ("n6", "NOISE 6")]
PAGES = [
    dict(id="SKY", key=0, tab=0, sub="touch a plate, or tap a drone button", cols=[
        col("DRONES", "teal", [("volt%d" % k, "VOLT %d" % k, D) for k in (1, 2, 4, 5)]),
        col("EFFECTOR", "orange", [("frql", "FILTER", J), ("resl", "RES", J), ("blend", "BLEND", J), ("vol", "MASTER", J)]),
        col("DRONE VOLUME", "grey", [("lvl_d%d" % k, "DRONE %d" % k, dict(room=88)) for k in (1, 2, 4, 5)]),
        col("VOICE MIXER", "grey", [("lvl_n3", "NOISE 3", J), ("lvl_n6", "NOISE 6", J), ("lvl_va", "OSC A", J), ("lvl_vb", "OSC B", J)])]),
    drone(1, 1, 0), drone(2, 1, 1), drone(4, 2, 0), drone(5, 2, 1),
    noise(3, 0), noise(6, 1),
    osc("a", 0), osc("b", 1),
    dict(id="PLATES", key=4, tab=2, sub="your own tuning for each plate", cols=[
        col("PLATES 1-4", "green", [("pt%d" % i, "PLATE %d" % i) for i in range(1, 5)]),
        col("PLATES 5-8", "green", [("pt%d" % i, "PLATE %d" % i) for i in range(5, 9)]),
        col("PLATES 9-12", "green", [("pt%d" % i, "PLATE %d" % i) for i in range(9, 13)]),
        col("PLAYING", "black", [("plates", "PLATES"), ("latch", "PAD LATCH"), ("snap", "SNAP SAWS"), ("root", "ROOT")])]),
    dict(id="MIX", key=5, tab=0, sub="pan on the left, volume on the right", cols=[
        col("PAN 1", "black", [("pan_" + c, n) for c, n in CH[:4]]), col("PAN 2", "black", [("pan_" + c, n) for c, n in CH[4:]]),
        col("VOLUME 1", "grey", [("lvl_" + c, n) for c, n in CH[:4]]), col("VOLUME 2", "grey", [("lvl_" + c, n) for c, n in CH[4:]])]),
    dict(id="FILTER", key=5, tab=1, sub="two 12 dB filters, then distortion", cols=[
        col("FILTER L", "orange", [("frql", "FREQ", J), ("resl", "RES", J), ("typl", "TYPE"), ("modl", "MOD", J)]),
        col("FILTER R", "orange", [("frqr", "FREQ", J), ("resr", "RES", J), ("typr", "TYPE"), ("modr", "MOD", J)]),
        col("MOD FROM", "orange", [("mscl", "LEFT"), ("mscr", "RIGHT"), ("link", "LINK")]),
        col("OUT", "orange", [("dist", "DIST"), ("gain", "GAIN"), ("vol", "MASTER")])]),
    dict(id="SPACE", key=6, tab=0, sub="two effect slots, one shared reverb", fill=False, cols=[
        col("DUAL EFFECTOR", "orange", [("pgl", "LEFT"), ("pgr", "RIGHT"), ("blend", "BLEND"), ("vol", "MASTER")]),
        col("X Y Z", "orange", [("fxx", "X", J), ("fxy", "Y", J), ("fxz", "Z", J)]),
        col("FROM", "orange", [("xsrc", "X FROM"), ("ysrc", "Y FROM"), ("zsrc", "Z FROM")]),
        col("AMOUNT", "orange", [("xamt", "X AMT"), ("yamt", "Y AMT"), ("zamt", "Z AMT")])]),
    dict(id="MOTION", key=7, tab=0, sub="slow things that move the rest", cols=[
        col("LFO A", "red", [("lwava", "WAVE"), ("lrata", "RATE"), ("lmula", "SPEED")]),
        col("LFO B", "red", [("lwavb", "WAVE"), ("lratb", "RATE"), ("lmulb", "SPEED")]),
        col("JOYSTICK", "red", [("stkx", "STICK X"), ("stky", "STICK Y"), ("drift", "DRIFT", dict(c="black"))])],
        frames=[((950, 48, 1248, 353), "WHERE IT GOES", "ink")],
        notes=[(972, 94, ["*DRONES", "LIGHT, then FROM", "", "*FILTER", "MOD, then MOD FROM", "", "*EFFECTS", "X Y Z, then FROM"])]),
    dict(id="SEQ", key=7, tab=1, sub="five steps: a value and a gate each", cols=[
        col("STEPS", "red", [("s%d" % i, "STEP %d" % i) for i in range(1, 5)]),
        col("CLOCK", "red", [("s5", "STEP 5"), ("stages", "STAGES"), ("srate", "RATE"), ("ssync", "SYNC")]),
        col("GATES", "red", [("g%d" % i, "GATE %d" % i) for i in range(1, 5)]),
        col("GATE TO", "red", [("g5", "GATE 5"), ("seqto", "PLAYS")])]),
]
