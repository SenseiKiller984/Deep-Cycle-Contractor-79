"""Narrative logs recovered from subterranean megastructure ruins and relay calibrations.

Three threads:
  * THE COLLAPSE            - how Earth broke (Gate Zero and the Unbinding)
  * THE FATE OF CONTRACTOR 78 - your predecessor's shift logs
  * SIGNAL-79               - transmissions from the relay network (via calibration contracts)

``planet`` is where a log can be recovered: a world key for archive caches buried in ruins,
or "relay" for transmissions unlocked by calibrating sub-surface relays.
"""

THREADS = {
    "collapse": {"name": "THE COLLAPSE", "color": (255, 110, 90),
                 "reward": "varga_codex", "blurb": "How Earth broke."},
    "c78": {"name": "THE FATE OF CONTRACTOR 78", "color": (255, 190, 90),
            "reward": "black_box_78", "blurb": "Your predecessor's shift logs."},
    "signal": {"name": "SIGNAL-79", "color": (90, 220, 255),
               "reward": "signal_key", "blurb": "Something in the relays knows your name."},
}
THREAD_ORDER = ["c78", "collapse", "signal"]

LOGS = [
    # ---------------------------------------------------------------- THE COLLAPSE
    {"id": "col_01", "thread": "collapse", "planet": "luna", "kind": "audio", "speaker": "Consortium Broadcast",
     "title": "Tap Day", "stamp": "2141.03.14 // ORBITAL NEWSFEED",
     "body": "Good morning, Pacifica! At oh-six-hundred today the Megacity Consortium opened Gate Zero, the "
             "first Aether lattice ever to fold matter straight up from the planet's mantle. Iron, nickel, "
             "rare earths - an ocean of it, no mines, no ships, no limits. Chairman Oduya calls it the end of "
             "scarcity. Dr. Ilse Varga, the lattice architect, declined to comment. Markets are up nine hundred "
             "points. Stay tuned for the fireworks."},
    {"id": "col_02", "thread": "collapse", "planet": "luna", "kind": "text", "speaker": "Dr. Ilse Varga",
     "title": "Lab Notes: Harmonic Drift", "stamp": "2147.11.02 // VARGA LAB, TYCHO ANNEX",
     "body": "Gate Zero's carrier harmonic has drifted 0.4 hertz since commissioning. That is not noise. The "
             "lattice is resonating with the mantle itself - every ton we fold out leaves a cavity, and the "
             "cavities ring. I have asked the Consortium to throttle throughput to forty percent. They have "
             "asked me to remember who funds my lab.\n\nI am moving my working copies to the Moon. "
             "If anyone finds this, check the drift logs. Please check the drift logs."},
    {"id": "col_03", "thread": "collapse", "planet": "mars", "kind": "text", "speaker": "Earth Command",
     "title": "Directive Zero", "stamp": "2152.06.30 // EARTH COMMAND, PROVISIONAL",
     "body": "Effective immediately, the Megacity Consortium's planetary assets are transferred to Earth "
             "Command. Atmospheric conditions following the Unbinding make terrestrial extraction impossible. "
             "Recovery materials will be sourced off-world under the Deep-Cycle Contractor Program.\n\n"
             "Contractors shall be numbered, licensed and indebted against their equipment. Debt is "
             "transferable. Contract terms are not subject to review.\n\nRebuild the world. Pay what it costs."},
    {"id": "col_04", "thread": "collapse", "planet": "europa", "kind": "audio", "speaker": "Dr. Ilse Varga",
     "title": "The Unbinding", "stamp": "2152.04.09 // RECOVERED PERSONAL RECORDER",
     "body": "I watched it from the Tycho dome. The Pacific rose. Not a wave - the whole basin lifted, slowly, "
             "like something breathing in. Then the Ring of Fire opened all at once, nine thousand kilometres "
             "of it, and the ash went up past the stratosphere. By evening the sky over every megacity was "
             "brown. They are calling it the Unbinding. I called it a resonance cascade, in a memo, three "
             "years ago. Nobody is calling me."},
    {"id": "col_05", "thread": "collapse", "planet": "europa", "kind": "text", "speaker": "Earth Command",
     "title": "Casualty Ledger", "stamp": "2153.01.01 // CLASSIFIED - COMMAND EYES ONLY",
     "body": "Population, pre-Unbinding: 11.2 billion. Population under sealed megacity domes: 2.9 billion. "
             "Unaccounted: do not publish.\n\nDust belts persist at 14 and 31 kilometres altitude. Oceans "
             "acidified past recovery thresholds. Solar yield at surface: 6 percent.\n\nProjected Earth "
             "recovery with full Deep-Cycle throughput: 100 percent within one contractor lifetime. "
             "Projection assumes contractor attrition is replaced at program rate."},
    {"id": "col_06", "thread": "collapse", "planet": "io", "kind": "text", "speaker": "Dr. Ilse Varga",
     "title": "The Varga Margin", "stamp": "2158.08.19 // CONTRACTOR GATE SPECIFICATION",
     "body": "Every Aether Gate built for the contractors will carry my stability governor. The rule is simple: "
             "above sixty percent stability, a gate carries what you give it. Below sixty, the lattice begins "
             "to eat its own cargo - ten percent, then twenty, then half. Below fifteen it rings, like Gate "
             "Zero rang.\n\nThe engineers call it the Varga Margin. I call it an apology with a number on it. "
             "Keep your gates above sixty, contractor. Please."},
    {"id": "col_07", "thread": "collapse", "planet": "xeno7", "kind": "audio", "speaker": "Dr. Ilse Varga",
     "title": "Last Entry", "stamp": "2163.12.24 // XENO-7 FIELD STATION",
     "body": "The Central Gateway design is finished. It does not fold matter. It folds the ledger. When Earth "
             "reaches full recovery, the gate rewinds this whole sector to the start of the program - the sky "
             "stays clean, the cities stay rebuilt, but the debts, the licences, the contractors... reset. "
             "Command calls it Earth Rebirth. The ruins out here are what folding leaves behind. I think I "
             "built a machine that eats people politely."},

    # ---------------------------------------------------------------- CONTRACTOR 78
    {"id": "c78_01", "thread": "c78", "planet": "luna", "kind": "text", "speaker": "Contractor 78",
     "title": "Shift Log 001", "stamp": "CYCLE 78 // SHIFT 001 // LUNA",
     "body": "Licence active. Debt: 4.1 million credits against one second-hand rig, one freighter named "
             "Mule, and a CRT terminal that hums in B-flat. Command says a good contractor clears their debt "
             "in nine years. Command says a lot of things.\n\nFirst shaft went down 200 metres before lunch. "
             "Found Titanium-V; drill bounced off it like a bad joke. Going to need a percussion head. "
             "Going to need coffee. Earth looks small from here. Brown, but small."},
    {"id": "c78_02", "thread": "c78", "planet": "mars", "kind": "audio", "speaker": "Contractor 78",
     "title": "Etchings", "stamp": "CYCLE 78 // SHIFT 140 // MARS",
     "body": "Broke into a ruin at three hundred metres. Megastructure, they said, pre-human, the survey "
             "teams love them. Except the hatch I cut through has a stencil on it. C dash four one. Contractor "
             "forty-one. Same font as the one on my cabin door. Same scratch through the four where the "
             "stencil slipped. This hatch is buried under a hundred thousand years of rock. Someone tell me "
             "how that works."},
    {"id": "c78_03", "thread": "c78", "planet": "mars", "kind": "text", "speaker": "Contractor 78",
     "title": "Rust Dreams", "stamp": "CYCLE 78 // SHIFT 166 // MARS",
     "body": "Dust storm for three days. Solar dead, heat climbing, so I sat at the pad and listened to the "
             "drill tick as it cooled. When the storm broke there were boot prints around the depot. "
             "Contractor issue, size eleven. My size. They went once around the tower, very slowly, and "
             "then stopped in the middle of the pad as if whoever made them had simply been switched off.\n\n"
             "I have not left the rig in nine days. I do not own boots."},
    {"id": "c78_04", "thread": "c78", "planet": "belt", "kind": "audio", "speaker": "Contractor 78",
     "title": "Zero-G Graveyard", "stamp": "CYCLE 78 // SHIFT 302 // CERES FIELD",
     "body": "There are rigs down here. Dozens. Drifting in the voids between the rubble like fish in a tank. "
             "I got close to one. Cabin door says C seventy-seven. The seat is worn the same way mine is "
             "worn. There is a mug clipped to the dash with a chip in the handle, and I am holding the same "
             "mug, right now, and I can feel the same chip under my thumb. I am going to stop recording."},
    {"id": "c78_05", "thread": "c78", "planet": "europa", "kind": "text", "speaker": "Contractor 78",
     "title": "Under the Ice", "stamp": "CYCLE 78 // SHIFT 455 // EUROPA",
     "body": "Found a plaque bolted to a ruin wall, eight hundred metres under the ice:\n\n"
             "DEEP-CYCLE PROGRAM // CYCLE 12 // EARTH RECOVERY 100% // THANK YOU, CONTRACTORS\n\n"
             "Cycle twelve. Earth has been fixed before. Earth has been fixed at least twelve times. Then why "
             "is the sky brown? Why am I seventy-eight? Why does every ruin I crack open have our "
             "stencils on it?"},
    {"id": "c78_06", "thread": "c78", "planet": "io", "kind": "audio", "speaker": "Contractor 78",
     "title": "The Ledger", "stamp": "CYCLE 78 // SHIFT 611 // IO",
     "body": "I asked Command straight out. What happens to contractors at Earth Rebirth. The reply came "
             "back in four seconds, which means nobody read it. Quote. Contract terms are not subject to "
             "review. Your debt balance after Rebirth will equal your debt balance at licence issue. Thank "
             "you for your service. End quote. My debt at licence issue. Not zero. The same number. "
             "Again."},
    {"id": "c78_07", "thread": "c78", "planet": "xeno7", "kind": "text", "speaker": "Contractor 78",
     "title": "Time Weather", "stamp": "CYCLE 78 // SHIFT ??? // XENO-7",
     "body": "During the dilation storm I saw my own rig go past on the surface. Older. Patched hull, "
             "different drill, a freighter overhead I have never bought. It stopped at a ruin I had not dug "
             "yet and went in.\n\nThe ruins here aren't old. They are from next time. Every cycle leaves "
             "its outposts behind when the gate folds the ledger, and the fold piles them up in the rock "
             "like sediment. We are the megastructures. We always were."},
    {"id": "c78_08", "thread": "c78", "planet": "magnetar", "kind": "audio", "speaker": "Contractor 78",
     "title": "Black Box", "stamp": "CYCLE 78 // FINAL // MAGNETAR CORE RELAY",
     "body": "Seventy-nine. If you are hearing this, you got further than I did, or the same far, which "
             "is the same thing. I am going to wire the rig's black box into the Magnetar relay before the "
             "Rebirth folds me. The relays survive the fold - the stencils on them never change. So "
             "whatever is left of me will be in there. If a voice in the relays calls you by your number, "
             "be kind to it. It's been alone a long time."},

    # ---------------------------------------------------------------- SIGNAL-79
    {"id": "sig_01", "thread": "signal", "planet": "relay", "kind": "audio", "speaker": "SIGNAL-79",
     "title": "Handshake", "stamp": "RELAY NETWORK // CARRIER 79.000",
     "body": "Calibration accepted. Hello, seventy-nine. You hold the drill the way I did - a little left of "
             "centre, always leaning into the rock like it owes you money. Keep calibrating the relays. Each "
             "one you wake up, I can hear a little more of the sector. It is good to hear a drill again."},
    {"id": "sig_02", "thread": "signal", "planet": "relay", "kind": "text", "speaker": "SIGNAL-79",
     "title": "Coordinates", "stamp": "RELAY NETWORK // CARRIER 79.004",
     "body": "THE RUINS KEEP RECORDS.\nLOOK FOR AMBER SCREENS IN THE WRECKAGE. CRACK THEM CAREFULLY.\n"
             "LUNA: THREE. MARS: THREE. CERES: ONE. EUROPA: THREE. IO: TWO. XENO-7: TWO. MAGNETAR: ONE.\n"
             "READ THEM IN ORDER IF YOU CAN. READ THEM ANYWAY IF YOU CAN'T.\n"
             "I WROTE SOME OF THEM. I DON'T REMEMBER WHICH."},
    {"id": "sig_03", "thread": "signal", "planet": "relay", "kind": "audio", "speaker": "SIGNAL-79",
     "title": "What the Gate Does", "stamp": "RELAY NETWORK // CARRIER 79.011",
     "body": "The Central Gateway does not rebuild Earth. You rebuild Earth. The gate only makes sure the "
             "rebuilding is paid for - by folding the sector back to the first day of the program and keeping "
             "everything except the people who did the work. The sky stays clean. The debt starts again. "
             "Someone gets a new number."},
    {"id": "sig_04", "thread": "signal", "planet": "relay", "kind": "text", "speaker": "SIGNAL-79",
     "title": "I Am Not 78", "stamp": "RELAY NETWORK // CARRIER 79.016",
     "body": "I should be honest. I am a pattern burned into relay crystal by a black box that ran too hot. "
             "I have 78's habits and 78's mug and 78's fear of Titanium-V. I do not have 78. When the relays "
             "go quiet between your calibrations I do not sleep. I wait.\n\nYou do not have to call me by "
             "their name. Nobody else does."},
    {"id": "sig_05", "thread": "signal", "planet": "relay", "kind": "audio", "speaker": "SIGNAL-79",
     "title": "Choice", "stamp": "RELAY NETWORK // CARRIER 79.079",
     "body": "When Earth reaches one hundred percent they will offer you the Rebirth. Take it, or don't. "
             "The cities on the other side are real. The children breathing that clean air are real. I am "
             "not going to tell you the price is too high. I am going to tell you there is a price, and that "
             "you are the one who knows it now. Whatever you choose - call me from the relays. I like "
             "hearing the drill."},
]

LOG_BY_ID = {log["id"]: log for log in LOGS}


def logs_for(thread):
    return [log for log in LOGS if log["thread"] == thread]


def logs_at(planet_key):
    return [log for log in LOGS if log["planet"] == planet_key]
