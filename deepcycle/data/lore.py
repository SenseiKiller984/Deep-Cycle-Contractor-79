"""Narrative logs recovered from subterranean megastructure ruins and relay calibrations.

Six threads:
  * THE COLLAPSE            - how Earth broke (Gate Zero and the Unbinding)
  * THE FATE OF CONTRACTOR 78 - your predecessor's shift logs
  * SIGNAL-79               - transmissions from the relay network (via calibration contracts)
  * THE LONG JUMP           - the survey corps that charted Andromeda, Cygnus and Magellan
  * THE SECOND SKY          - what waits beyond the Fold, and who got there first
  * VOICES OF THE CONCORD   - the Vaskari Speaker's transmissions (via Concord contracts)

``planet`` is where a log can be recovered: a world key for archive caches buried in ruins,
"relay" for transmissions unlocked by calibrating sub-surface relays, or "concord" for
transmissions that come with completed Concord contracts.
"""

THREADS = {
    "collapse": {"name": "THE COLLAPSE", "color": (255, 110, 90),
                 "reward": "varga_codex", "blurb": "How Earth broke."},
    "c78": {"name": "THE FATE OF CONTRACTOR 78", "color": (255, 190, 90),
            "reward": "black_box_78", "blurb": "Your predecessor's shift logs."},
    "signal": {"name": "SIGNAL-79", "color": (90, 220, 255),
               "reward": "signal_key", "blurb": "Something in the relays knows your name."},
    "longjump": {"name": "THE LONG JUMP", "color": (200, 160, 255),
                 "reward": "jump_compass", "blurb": "The survey corps that went first."},
    "secondsky": {"name": "THE SECOND SKY", "color": (190, 140, 255),
                  "reward": "fold_lens", "blurb": "Someone crossed the Fold before you."},
    "concord": {"name": "VOICES OF THE CONCORD", "color": (90, 230, 190),
                "reward": "concord_seal", "blurb": "The Vaskari remember humanity."},
}
THREAD_ORDER = ["c78", "collapse", "signal", "longjump", "secondsky", "concord"]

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

    # ---------------------------------------------------------------- THE LONG JUMP
    {"id": "lj_01", "thread": "longjump", "planet": "lumen", "kind": "audio", "speaker": "Survey Lead Mara Quist",
     "title": "First Light in Andromeda", "stamp": "JUMP +0 // SURVEY CORPS, LUMEN'S REST",
     "body": "Survey Lead Mara Quist, Long Jump Corps, first boots on Lumen's Rest. Two point five million "
             "light years in one fold and my coffee is still warm. The dunes sing when the wind crosses them - "
             "a glass note, low, like a finger on a wine rim. Ion storm on the horizon. Earth Command wants "
             "Prism Opal by the ton. I want to know why there are ruins out here built to our gauge."},
    {"id": "lj_02", "thread": "longjump", "planet": "halcyon", "kind": "text", "speaker": "Survey Lead Mara Quist",
     "title": "Same Bolts", "stamp": "JUMP +41 DAYS // HALCYON SHARD, CAVERN 9",
     "body": "The plating in the Halcyon caverns uses a hex bolt pattern I have seen exactly once before: in "
             "Varga's Gate Zero schematics. Not similar. Identical, down to the thread pitch.\n\nContractor "
             "78's logs say the ruins in Sol are ours, left behind by other cycles. These are not ours: no "
             "stencils, no numbers, and the sealant is older than the Moon's oldest crater.\n\nI have filed "
             "the report under 'coincidence' because the form has no box for 'we were copying someone'."},
    {"id": "lj_03", "thread": "longjump", "planet": "glasswind", "kind": "text", "speaker": "Earth Command",
     "title": "Volatile Materials Advisory", "stamp": "LONG JUMP DIRECTIVE 7 // ANDROMEDA THEATRE",
     "body": "Sparkstone seams fuse within seconds of exposure to atmosphere. Contractors are reminded that "
             "rig damage incurred while extracting volatile materials is billed to the contractor.\n\n"
             "Survey Lead Quist's request to suspend Sparkstone extraction pending study of the ruins is "
             "denied. The ruins are not a resource. Sparkstone is.\n\nAll Prism Opal is to be "
             "routed through Earth Orbital Hub. Price discovery is the Bureau's job, not the corps'."},
    {"id": "lj_04", "thread": "longjump", "planet": "andros", "kind": "audio", "speaker": "Survey Lead Mara Quist",
     "title": "The Licence Archive", "stamp": "JUMP +112 DAYS // ANDROS PRIME, CORE VAULT",
     "body": "There is an archive under Andros Prime. Crystal tablets, thousands of them. Each one is a galaxy. "
             "Each galaxy has a list of worlds and a mark beside every world. We cracked the notation tonight. "
             "The marks are licences. Somebody licensed extraction rights across the whole sky, long before "
             "us. Sol is on tablet four hundred and six. Every world in Sol is marked. Earth too."},
    {"id": "lj_05", "thread": "longjump", "planet": "verdance", "kind": "text", "speaker": "Survey Lead Mara Quist",
     "title": "It Grows Back", "stamp": "JUMP +190 DAYS // VERDANCE BASE CAMP",
     "body": "Bloomcrystal regrows where you cut it. The jungle regrows over your trenches in a week. The rain "
             "regrows nothing, it only eats: three rigs lost their canopies before we learned to drill in the "
             "dry hours.\n\nUnder the jungle there is a megastructure, the same gauge as Halcyon. The roots "
             "go around it, carefully, like they were told to. I am beginning to think this whole galaxy "
             "was a garden, and someone left the gardener's gate open."},
    {"id": "lj_06", "thread": "longjump", "planet": "sporeholm", "kind": "audio", "speaker": "Survey Lead Mara Quist",
     "title": "The Humming", "stamp": "JUMP +203 DAYS // SPOREHOLM, NIGHT SHIFT",
     "body": "The spore forests hum at sixty-one hertz. My techs tuned a lattice coil to it on a dare and the "
             "coil held stable. Perfectly stable. Better than anything Varga ever got out of Gate Zero. The "
             "forest is doing what our gates cannot - holding a fold open without ringing. Earth Command "
             "says to file it under biology. I am filing it under 'they knew how to do this safely'."},
    {"id": "lj_07", "thread": "longjump", "planet": "tanglewood", "kind": "text", "speaker": "Survey Lead Mara Quist",
     "title": "Rail Under the Roots", "stamp": "JUMP +260 DAYS // TANGLEWOOD DEEP, KM 14",
     "body": "Old rail lines run under Tanglewood's roots, and the gauge is wrong for us - wider, built for "
             "something with longer strides. The tracks all run one way: toward Cygnus Heart.\n\nWe followed "
             "them in the dark for nine days. Every station along the line has the same carving over the "
             "door. Our linguist thinks it means 'last train'. I think it means they left in a hurry."},
    {"id": "lj_08", "thread": "longjump", "planet": "cygheart", "kind": "audio", "speaker": "Survey Lead Mara Quist",
     "title": "Sixty-One Percent", "stamp": "JUMP +271 DAYS // CYGNUS HEART, GATE RING",
     "body": "There's a gate in the lava at Cygnus Heart and it's still running. Sixty-one percent load. Just "
             "over the Varga Margin, as if whoever built it knew exactly where the cliff edge was and parked "
             "beside it for a hundred thousand years. They didn't push it. They didn't need to. I keep thinking "
             "about Gate Zero at full throttle. I keep thinking about the Pacific breathing in."},
    {"id": "lj_09", "thread": "longjump", "planet": "wellspring", "kind": "text", "speaker": "Survey Lead Mara Quist",
     "title": "Tide Tables", "stamp": "JUMP +330 DAYS // WELLSPRING SURVEY STATION",
     "body": "Gravity on Wellspring comes in like a tide: twice a day it surges, twice a day it ebbs. Levitite "
             "falls upward when you free it. Repulsite throws your rig off the face.\n\nThe ruins here have "
             "tide tables carved into the walls, going back further than our calendar does. The last entry is "
             "not a tide. It is a direction, pointing down, toward the Magellan Abyss, with one word beside "
             "it that our linguist will not translate in front of the crew."},
    {"id": "lj_10", "thread": "longjump", "planet": "tethys", "kind": "audio", "speaker": "Survey Lead Mara Quist",
     "title": "Late Letters", "stamp": "JUMP +??? // TETHYS ANOMALY, CLOCKS DISAGREE",
     "body": "Time is wrong on Tethys. My wrist says Tuesday, the rig says the following March. A letter from my "
             "sister arrived before she sent it. She asks how the Abyss was. I have not been to the Abyss. "
             "Apparently I will. Apparently I write her from the bottom, and the handwriting is mine, and it "
             "says: it is beautiful on the other side, do not tell Command, I am not coming home."},
    {"id": "lj_11", "thread": "longjump", "planet": "driftwater", "kind": "text", "speaker": "Earth Command",
     "title": "Personnel Notice: Quist, M.", "stamp": "LONG JUMP ADMINISTRATION // MAGELLAN THEATRE",
     "body": "Survey Lead Mara Quist failed to report at the Driftwater rendezvous. Her rig was recovered "
             "drifting in the ice shell's own gravity well, empty, its logs wiped except for a single "
             "coordinate set inside the Magellan Abyss.\n\nQuist is presumed lost. Her outstanding equipment "
             "debt is transferred to the next contractor assigned to the Magellan theatre.\n\nThat is you, "
             "Contractor 79. Condolences are not billable."},
    {"id": "lj_12", "thread": "longjump", "planet": "abyss", "kind": "audio", "speaker": "Survey Lead Mara Quist",
     "title": "The Seam", "stamp": "JUMP +401 DAYS // MAGELLAN ABYSS, FLOOR",
     "body": "Bottom of the Abyss. There's a gate down here facing a seam in space, and through the seam there "
             "is light, and the light is the wrong colour for any star I know. The archive tablets were never "
             "a list of conquests. They were a list of worlds someone stopped mining. When every world here is "
             "licensed to one name, the seam will read it as a key. That is how it was built. I am going "
             "through. Whoever finishes the list - follow me."},
    # ---------------------------------------------------------------- THE SECOND SKY
    {"id": "ss_01", "thread": "secondsky", "planet": "kesh", "kind": "audio", "speaker": "Contractor 31",
     "title": "Hello, Seventy-Nine", "stamp": "KESH // VASKARI MINING HALL 3",
     "body": "If you are reading this, you are human, and you came through the seam, and the Concord sent you "
             "to Kesh first because they send everyone to Kesh first. I'm Contractor Thirty-One. Yes, that "
             "Thirty-One. Earth Command wrote me off a century ago your time. It's been nine years for me. "
             "Time runs slow on this side. Drill the Sky-Iron, it's honest stuff. And be polite to the miners."},
    {"id": "ss_02", "thread": "secondsky", "planet": "vey", "kind": "text", "speaker": "Contractor 31",
     "title": "Battery World", "stamp": "VEY // SUNSTONE FIELDS, DUSK",
     "body": "Vey is where the Concord keeps its power: whole deserts of Sunstone, charging in the day, glowing "
             "at night. They could light a thousand worlds with it. They light forty.\n\nI asked an elder why. "
             "She said: we tried a thousand once. It is called the Hollow Crown now. Then she bought my ore at "
             "a fair price and would not take a credit more, and I did not understand that either, back then."},
    {"id": "ss_03", "thread": "secondsky", "planet": "goldteeth", "kind": "audio", "speaker": "Survey Lead Mara Quist",
     "title": "Quist, Alive", "stamp": "GOLDEN TEETH // SPIRE CAMP",
     "body": "It's Quist. I made it. The Golden Teeth sing when the wind comes off the plains, and the Vaskari "
             "sing back, and it took me four months to realise they were singing prices. The whole economy is "
             "a choir. If you send everything back to Earth, Earth will pay you triple and you will wait "
             "forever for the freighters. If you sell here, you are part of the song. Both are allowed. Choose."},
    {"id": "ss_04", "thread": "secondsky", "planet": "penumbra", "kind": "text", "speaker": "Contractor 31",
     "title": "Pearls in the Rock", "stamp": "PENUMBRA // NEBULA EDGE",
     "body": "The Umbral Pearls on Penumbra look exactly like rock until your drill touches them. The Vaskari "
             "say the pearls learned to hide during the Crown years, when miners stripped every bright thing "
             "on every world. Evolution, or something like it, under a dark nebula.\n\nI do not know if that is "
             "true. I know I have broken three bits on what I thought was basalt. Scan everything twice."},
    {"id": "ss_05", "thread": "secondsky", "planet": "hush", "kind": "audio", "speaker": "Contractor 31",
     "title": "The Treaty Room", "stamp": "HUSH // TREATY HALL, BELOW THE ICE",
     "body": "Hush is where the Vaskari signed the Concord. Every faction of the old Crown, in one frozen room, "
             "agreeing to stop. Stop folding worlds. Stop chasing the next galaxy. Stop pretending growth was "
             "the same thing as living. There's a line carved over the door. My Vaskari is bad, but I think it "
             "says: we had enough before we had everything."},
    {"id": "ss_06", "thread": "secondsky", "planet": "blackwater", "kind": "text", "speaker": "Earth Command",
     "title": "Xeno-Materials Directive", "stamp": "EARTH XENO-MATERIALS BUREAU // ORDER 1",
     "body": "Second Sky materials command extraordinary prices on Earth's recovering markets: up to three times "
             "their local Concord value. Contractors are instructed to route all Fold freight to Earth.\n\n"
             "The Bureau acknowledges the Earth route is approximately four times longer than the Concord route. "
             "Freighter time is a contractor expense.\n\nContractors found to be 'going native' on Aurelion "
             "will have their licence reviewed. Remember who rebuilt you."},
    {"id": "ss_07", "thread": "secondsky", "planet": "kindle", "kind": "audio", "speaker": "Contractor 31",
     "title": "A Young World", "stamp": "KINDLE // NIGHTSIDE",
     "body": "Kindle is still on fire, the way Earth was once, before oceans. The Vaskari leave it alone mostly. "
             "They take a little Phoenix Ash, which grows back in the ashfall anyway, and they leave. I asked "
             "why they do not mine it out. The answer was a question: what would it become, if we let it? "
             "I think about Earth. I think about what it might have become."},
    {"id": "ss_08", "thread": "secondsky", "planet": "ashfall", "kind": "text", "speaker": "Survey Lead Mara Quist",
     "title": "Two Kinds of Grave", "stamp": "ASHFALL // MEMORIAL PLAIN",
     "body": "There are human graves on Ashfall. Thirty of them, laid out beside Vaskari cairns, the same spacing, "
             "the same care. Contractors one through thirty. Every number Earth Command 'retired' came through "
             "the seam, and every one of them stayed.\n\nThirty-One is the only one still drilling. Thirty-One "
             "dug the graves. I helped with the last row. There is room left for more. I hope it stays empty."},
    {"id": "ss_09", "thread": "secondsky", "planet": "emberthrone", "kind": "audio", "speaker": "Contractor 31",
     "title": "Switched Off", "stamp": "EMBER THRONE // GATE CROWN, LAVA LINE",
     "body": "The Ember Throne gate is the size of a moon. It could fold a planet's mantle into orbit in an "
             "afternoon. The Concord switched it off, on purpose, and let it sink into the lava sea. It takes "
             "them another inch every year. Nobody stops it. I stood on the rim today and understood, finally, "
             "what Varga was trying to tell everyone. You don't need the biggest gate. You need the courage "
             "to turn it off."},
    {"id": "ss_10", "thread": "secondsky", "planet": "corona", "kind": "text", "speaker": "Contractor 31",
     "title": "The Crown Years", "stamp": "CORONA // THRONE-WORLD, SUNWARD FACE",
     "body": "The Hollow Crown was an empire of throne-worlds, each one wrapped around a captured star. Crownsteel "
             "is what they built with: the hardest alloy in either universe, so hard you need a lattice bit "
             "just to scratch it.\n\nThey ran out of worlds. Then they ran out of stars. Then they ran out of "
             "each other. The Concord is what grew in the ashes. Earth is rebuilding at the same speed the "
             "Crown burned. I notice that."},
    {"id": "ss_11", "thread": "secondsky", "planet": "throneruins", "kind": "audio", "speaker": "Contractor 31",
     "title": "The Ledger Engine", "stamp": "THRONEWORLD RUINS // ENGINE HALL",
     "body": "This is where they built the first Ledger Engine. It's a beacon. When the Crown fell, the Concord "
             "used it to broadcast a warning into every universe they could reach: the lattice design, labelled "
             "with every way it fails. Somewhere in Sol, a long time later, a brilliant woman named Varga "
             "received a fragment of it. She got the blueprint. She lost the warning. You know the rest."},
    {"id": "ss_12", "thread": "secondsky", "planet": "lastcrown", "kind": "audio", "speaker": "Contractor 31",
     "title": "The Edge of Everything", "stamp": "THE LAST CROWN // BEYOND THE MAPS",
     "body": "Nothing beyond the Last Crown. No seam, no next sky, no list of worlds. Just work, and what you "
             "trade it for. I'm going home to Aurelion, Seventy-Nine. Not Earth. Aurelion. You'll have to choose "
             "too, someday: haul it all home for triple and wait, or sell where you stand and live a little. "
             "Either way, the drill sounds the same. I always liked hearing it."},
    # ---------------------------------------------------------------- VOICES OF THE CONCORD
    {"id": "cc_01", "thread": "concord", "planet": "concord", "kind": "audio", "speaker": "Speaker Ilth",
     "title": "Everyday Prices", "stamp": "CONCORD EXCHANGE // AURELION, FIRST TIDE",
     "body": "Contractor. You ask why we pay the everyday price and not the price of rarity. On Earth, what comes "
             "from another sky is rare, and so it is dear. Here, it is only Tuesday. We will not pretend your "
             "ore is a miracle to make you love us. We will pay what it is worth, every time, and you will "
             "know that the price is true. That is what the Concord sells. Truth, at a fair rate."},
    {"id": "cc_02", "thread": "concord", "planet": "concord", "kind": "text", "speaker": "Speaker Ilth",
     "title": "On Seventy-Nine Numbers", "stamp": "CONCORD EXCHANGE // SPEAKER'S RECORD",
     "body": "Your Earth numbers its contractors and forgets them. We kept the count for you. Thirty came through "
             "the seam before Thirty-One. Seventy-Eight did not come at all; we listened for them a long time.\n\n"
             "It is a strange thing, to be remembered better by strangers than by your own world. We do not "
             "say this to turn you from Earth. We say it so that someone has said it."},
    {"id": "cc_03", "thread": "concord", "planet": "concord", "kind": "audio", "speaker": "Speaker Ilth",
     "title": "The Warning We Sent", "stamp": "CONCORD EXCHANGE // AURELION, LOW TIDE",
     "body": "We sent the Ledger Engine's warning into every sky we could reach. We could not choose who would "
             "hear it. Your Doctor Varga heard half of it, and built Gate Zero, and your ocean breathed in. For "
             "that, the Concord apologises, in the old form, kneeling. It was our voice that taught you to "
             "dig too deep. Let it be our voice that teaches you when to stop."},
    {"id": "cc_04", "thread": "concord", "planet": "concord", "kind": "audio", "speaker": "Speaker Ilth",
     "title": "A Seal for the Contractor", "stamp": "CONCORD EXCHANGE // SPEAKER'S GIFT",
     "body": "You have traded with us honestly, through good tides and lean. The Concord offers you its seal. "
             "It is not citizenship, and it is not a debt. It means only this: on Aurelion, your price is "
             "always true, and your name is always kept. Carry it back across the seam if you wish. Show it to "
             "Earth. Perhaps one day they will want one of their own."},
]

LOG_BY_ID = {log["id"]: log for log in LOGS}


def logs_for(thread):
    return [log for log in LOGS if log["thread"] == thread]


def logs_at(planet_key):
    return [log for log in LOGS if log["planet"] == planet_key]
