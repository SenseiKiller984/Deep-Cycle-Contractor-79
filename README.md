# Deep-Cycle: Contractor 79
### Aether & Alloy — Trans-Earth Extraction

You are Contractor 79: a debt-laden, solitary industrial miner on a resource-starved future Earth.
Drive a heavy mining rig through the strata of 35 worlds in eight galaxies and two universes, harvest
exotic ores that fight back, haul them home by freighter, kinetic mass driver and finally Aether Gate,
fulfil contracts for unseen factions, and grow a **1,789-node skill constellation** until Earth is
rebuilt — then trigger an **Earth Rebirth** and do it all again, stronger.

Runs on **Windows and Linux** (Python 3.10+ with [pygame-ce](https://pyga.me/)). All art and sound
are generated procedurally at runtime, so there are no asset files.

---

## Quick start

### Windows
1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/) and tick
   **"Add python.exe to PATH"** during setup.
2. Double-click **`run.bat`**. The first launch creates a private `.venv` and installs pygame-ce.

### Linux
```bash
./run.sh
```
The first launch creates `.venv` and installs pygame-ce. (Debian/Ubuntu may need
`sudo apt install python3-venv` first.)

### Manual (any OS)
```bash
python -m pip install -r requirements.txt
python main.py
```
Options: `--windowed`, `--fullscreen`, `--data-dir DIR`. Press **F11** to toggle fullscreen in-game.
The window is resizable and scales cleanly.

### Standalone executable
```bash
python scripts/build.py        # or scripts\build_windows.bat / scripts/build_linux.sh
```
This produces `dist/DeepCycle-Contractor79.exe` (Windows) or `dist/DeepCycle-Contractor79` (Linux).
Build on the OS you are shipping for — PyInstaller does not cross-compile. The GitHub Actions workflow
builds and smoke-tests both on every push and attaches them as downloadable artifacts.

**Three save slots.** Each slot is an independent contractor. Use **Save Slots** on the title screen to
load, start, overwrite or delete a slot; overwriting and deleting both ask for confirmation. **Continue**
resumes the slot you played last. Saves live in `%APPDATA%\DeepCycleContractor79\` on Windows and
`~/.local/share/deep-cycle-contractor-79/` on Linux, as `save1.json` to `save3.json`. A pre-slots
`save.json` is moved into slot 1 automatically. The game autosaves every minute and on every uplink,
deploy and quit.

---

## Controls

| Key | Action |
| --- | --- |
| **A / D** or **← / →** | Drive. Push into a wall while grounded to drill sideways |
| **S** or **↓** | Drill down |
| **W / ↑ / Space** | Thrusters (costs energy, adds heat) |
| **Q** | Pulsed laser cooling burst — vent heat before it detonates |
| **E** | Deploy / release anchor (resists graviton collapses) |
| **F** | Sonar scan (needs the Deep Scanner) |
| **J** | Jettison the heaviest cargo stack |
| **C** (hold) | Calibrate a sub-surface relay |
| **B** | Build mode: **1–4** pick a structure, click to place it on the surface, **X** (twice) to demolish, **B** / **Esc** / right-click to exit |
| **Tab** | Active contracts · **H** field manual · **Esc** pause / emergency recall |
| **Enter** (on the gold pad) | Uplink to the Earth Command terminal |
| Terminal | **1–9** tabs · **C** constellation · **Esc** return to the rig |
| Constellation | Click to allocate · right-click to refund · drag / WASD to pan · wheel to zoom · **/** to search |

---

## The loop

1. **Mine and scavenge.** Dig through soil, rock and deep strata; crack megastructure ruins for scrap
   and Ancient Data Cores (decoded into Insight).
2. **Return to the pad.** Landing unloads your cargo into the planetary depot and repairs and recharges
   the rig for credits.
3. **Haul it home.** From the terminal, dispatch freighters, or later let kinetic mass drivers and
   Aether Gates move the depot to Earth's vault.
4. **Refine, sell, deliver.** Smelt raw ore into ingots, play the drifting market, and fulfil contracts.
5. **Grow.** Spend credits and ingots in the Workshop, and Insight on the Constellation.
6. **Rebuild Earth.** Supply five megaprojects to reach 100% recovery, then trigger an **Earth Rebirth**
   for Dark Matter Cores and the Meta-Constellation.

### Exotic ores (they fight back)
| Ore | Tier | Mechanic |
| --- | --- | --- |
| Pyro-Silicate | 1 | **Thermal instability** — drilling spikes rig heat; over the limit you detonate. Pulse-cool with **Q**. |
| Lunar Titanium-V | 1 | **Hardness** — standard bits ricochet; needs a Percussion Drill Head. |
| Graviton-Quartz | 2 | **Negative mass** — collapses loose rock onto an unanchored rig; lightens your cargo. |
| Bio-Mercurite | 3 | **Sentient flow** — flees your drill and creeps toward your reactor. Corner it, or buy Magnetic Containment. |
| Chrono-Ferrite | 3 | **Temporal shift** — phases out every 4 s, resetting progress. The Phase-Anchor Drill freezes it. |
| Cryo-Aetherite | 4 | **Freezing aura** — drill speed −80% without a Thermal Pre-Heater; cools the rig. |
| Exotic Dark Matter | 4 | **Void drain** — siphons rig energy while drilled. |
| Neutronium-X | 5 | **Gravitational pull** — 50 t per unit; drags the rig in, and overweight locks your thrusters. |

Each new galaxy brings its own ores:

| Ore | Tier | Where | Mechanic |
| --- | --- | --- | --- |
| Prism Opal | 5 | Andromeda | **Prismatic split** — shatters into bonus fragments of other ores. |
| Sparkstone | 5 | Andromeda | **Volatile** — fuses once exposed to open air and detonates 3 s later. Drill it first. |
| Bloomcrystal | 6 | Cygnus | **Regrowth** — re-seeds into nearby rock, so you can harvest the seam again. |
| Caustic Jade | 6 | Cygnus | **Corrosive** — eats the hull while you drill; fit an Acid-Lined Bit. |
| Levitite | 7 | Magellan | **Levitation** — every unit in the hold loosens gravity's grip on the rig. |
| Repulsite | 7 | Magellan | **Repulsion** — shoves the rig away; only an anchored rig (**E**) can bite into it. |
| Sky-Iron, Glass Salt | 6 | Second Sky | The Concord's everyday metal; glass salt chills the rig. |
| Choir Quartz | 7 | Second Sky | **Harmonic cascade** — break one crystal and the whole connected seam sings apart. |
| Sunstone | 7 | Second Sky | **Solar bleed** — pours energy into the rig, and far more heat. |
| Umbral Pearl | 8 | Second Sky | **Mimicry** — looks exactly like bare rock until scanned or lit up close. |
| Night-Glass | 8 | Second Sky | **Void drain** — siphons rig energy while drilled. |
| Phoenix Ash | 9 | Second Sky | **Extreme heat** — heat climbs twice as fast as Pyro-Silicate. |
| Cinder Pearl | 9 | Second Sky | **Volatile** — exposed pearls detonate after 3 s. |
| Crownsteel | 10 | Second Sky | **Lattice-hard** — only a Concord Lattice Bit cuts it. |
| Starheart | 10 | Second Sky | **Gravitational pull** — 80 t per unit. |

### Field drones
Drones you assign to a world (Logistics tab) ride in your rig's bay while you're deployed there. Whenever a
revealed ore vein is exposed to open air — your tunnels, caves, the sky — a drone launches from the rig,
paths through the tunnels to it, laser-mines it, chains to nearby veins until its hopper is full, flies up to
the surface depot to deposit, then returns to the rig and docks. Drones won't touch Neutronium-X (too heavy),
and need Magnetic Containment for Bio-Mercurite or the Phase-Anchor Drill for Chrono-Ferrite. On worlds you
aren't standing on, drones keep mining abstractly.

### Surface outposts
Press **B** on the surface to place structures. They sit on concrete foundations, persist across new dig
sites and saves, and work from anywhere once built:

| Structure | Effect |
| --- | --- |
| Outpost Refinery | Smelts the world's depot ore into ingots on-site; they ship home already refined |
| Mass-Driver Cannon | Fires depot cargo to Earth at 2.2 t/s per cannon (up to 3), zero fuel |
| Battery Station | Recharges the rig in range, powers outpost refineries (+50%) and raises gate stability |
| Aether Gate Ring | Instant transfer to Earth; you set throughput against stability in Logistics |

### Lore: the archive
Amber screens in megastructure ruins are **archive caches**. Drill one to recover a log, and ruin plating
occasionally yields a data fragment. Calibrating relays for SIGNAL-79 unlocks its transmissions. The
terminal's **ARCHIVE** tab holds 48 logs across six threads: *The Fate of Contractor 78*, *The Collapse*,
*SIGNAL-79*, *The Long Jump* (one log on each world of Andromeda, Cygnus and Magellan), *The Second Sky*
(who crossed the Fold before you) and *Voices of the Concord* (carried by Concord contracts). Text logs type out on the CRT. Encrypted audio records must be decrypted, then play back
through a synthesised radio voice while the transcript appears. Completing a thread recovers a relic.

### Sound
Everything you hear is synthesised at runtime:

- **Music:** a generative ambient score whose mood changes per scene and per world, and thins out as you
  dig deeper or overheat.
- **Drilling:** the drill's pitch and grind follow the hardness of the rock under the bit.
- **Warnings:** klaxons sound as heat nears detonation.
- **Aether Gates:** gates announce changes in stability and hum louder or quieter with your distance from
  the ring.

Music volume is in Settings and the pause menu.

### Worlds
**Sol Reach:** Luna → Mars (dust storms, gas pockets) → Ceres Field (micro-meteors, near-zero gravity) →
Europa (crushing pressure, deep cold) → Io (flowing lava, heat) → Xeno-7 (time-dilation storms,
ancient ruins) → Magnetar Core (radiation, 1.5 g).

The **STAR MAP** has a tab per galaxy. A galaxy opens with a **jump licence**, which you can buy once every
world in the previous galaxy is licensed:

| Galaxy | Jump licence | Worlds | Hazards |
| --- | --- | --- | --- |
| Andromeda Drift | 500,000 cr | Lumen's Rest, Halcyon Shard, Glasswind, Andros Prime | ion storms (energy drain, scanner offline), glass storms |
| Cygnus Tangle | 1,500,000 cr | Verdance, Sporeholm, Tanglewood Deep, Cygnus Heart | acid rain (needs an Acid Canopy), darkness |
| Magellan Wells | 3,000,000 cr | Wellspring, Tethys Anomaly, Driftwater, Magellan Abyss | gravity flux, radiation |

### The Second Sky
License all 19 worlds of the Prime universe and the seam at the bottom of the Magellan Abyss opens onto
**the Second Sky**: a second universe with four galaxies of its own — the Aurelian Cluster, the Umbral
Veil (8M cr), the Ember Spiral (15M cr) and the Hollow Crown (30M cr), 16 worlds in all. The Fold stays
open through saves and Earth Rebirths.

Progression there is much harder: rock is 30% harder, veins are 30% leaner, hazards deal 60% more damage, every
world is tier 8–12, and freighters need **Fold Drives** (Workshop).

Your new home port is **Aurelion**, homeworld of the Vaskari Concord. Every Second Sky depot has a route
toggle in **LOGISTICS**:

- **Concord (default):** a short haul to the **Concord Exchange** (the new **CONCORD** tab), where the
  aliens pay their everyday local price.
- **Earth:** freighters take **3.75× as long** (and burn 3.75× the fuel), but humans pay **3×** for goods
  from another universe.

Mass drivers and Aether Gates in the Second Sky always feed the Concord. Concord contracts pay out from
the Exchange; Earth's Xeno-Materials Bureau posts delivery contracts at the Earth premium.

### Logistics evolution
**Phase 1 — Freighters:** travel timers, fuel, mass-dependent return speed, re-entry burn and debris
losses; upgrade drives (Chemical → Ion → Fusion → Antimatter → Fold), bays, heat shields, autopilot and turrets.
**Phase 2 — Kinetic mass drivers:** continuous zero-fuel launches from low-gravity worlds, with a miss chance.
**Phase 3 — Aether Gates:** instant transfer whose throughput level trades against stability. Below
60%, quantum decay destroys 10–50% of the transfer; below 15%, resonance shockwaves can knock a gate
offline.

### Out of credits?
You can't get permanently stuck, even with 0 credits and an empty vault:

- **Dispatch on credit:** when a depot has cargo but you can't afford the fuel, its button becomes
  **DISPATCH ON CREDIT**. Earth Command fronts the money you're missing for a 15% fee. Until the debt is
  repaid, half of every later payment goes toward it, or you can pay it off with **REPAY NOW** in
  Logistics. The credit line always covers at least two runs on your most expensive route.
- **Sell on-site:** every depot with cargo has a **SELL ON-SITE** button. A local salvage broker buys the
  cargo where it is, at 40% of the market price (Earth's, or the Concord's in the Second Sky). No
  freighter or fuel is needed.
- **Mining stays free:** when you're broke, the landing pad still recharges energy and patches the hull
  up to 40%, and a destroyed rig is replaced at no charge.
- **A field job is always on offer:** the contract board always has at least one harvest, salvage or
  calibration job that pays on completion in the field, with no freighter needed. Guaranteed harvest jobs
  only ask for ores your rig can mine with its current gear.

### The Constellation of the Contractor
There are 1,289 nodes in six branches — Extraction (red), Logistics (gold), Teleportation (purple),
Metallurgy (teal), Swarms (blue) and Adaptation (green):

- **Minor** circles give small stat increments.
- **Notables** bundle several stats.
- **Major** hexagons grant gear and fleet licences.
- **15 keystone stars** fundamentally change play: Shatterpoint Resonance, Over-Drill Protocol,
  Mass-Slip Navigation, Shadow Broker, Orbital Drop-Shipping, Tetherless Singularity, Matter Fusion
  Transit, Subatomic Alchemy, Cold-Smelting Matrix, Singularity Furnace, Hivemind Sub-Core, Automated
  Monopoly, Hazard Absorption Converter, Kinetic Cargo and Geo-Thermal Battery.
- **12 mastery bridges** (diamonds) fuse neighbouring branches.

Beyond the keystones lies **the Outer Expanse**: 500 more nodes, for **1,789 in total**. 150 of them are
**unique** (octagons), each hand-made with its own name and effects:

- **Per-world bonuses:** drill speed, hazard resistance, freighter routes, gate stability and drone output
  for a specific world.
- **Per-ore bonuses:** yield, heat, market value, refining speed and ingot value for a specific ore.
- **Per-contract bonuses:** payouts for a specific contract type.
- **29 one-of-a-kind mechanics**, for example:
  - *First Strike Doctrine:* +3 ore from the first vein you break after each deployment.
  - *Echo-Lock Bit:* Chrono-Ferrite phase shifts no longer reset drill progress.
  - *Value Sorter:* a full hold dumps cheap ore to make room for richer ore.
  - *Gate Shepherd:* resonance shockwaves can't destroy depot cargo or drones.
  - *Overcharge Protocol:* pad service is free when you return with a full hold.

Six cross-branch **Paragons** link neighbouring branches at the frontier. The original 1,289 nodes are
unchanged, so older saves keep their allocations.

The **Meta-Constellation** now has 73 permanent upgrades, including:

- Quantum Bank II, Core Resonance, Long Cycle and Fold Resonance (more Dark Matter Cores per rebirth);
- licences for Xeno-7 and Magnetar Core at the start of each cycle;
- Andromeda, Cygnus and Magellan star charts (start with the jump licences), the Second Sky Charter
  (start with the Aurelian Cluster licensed) and Fold Drive Blueprints;
- Acid-Proof, Storm-Chaser and Lattice legacies (start with the new galaxies' gear);
- Cartographer's Guild, Long-Haul Pact, Concord Ambassador, Xeno Appraiser, Xeno-Geology, Fold Hardening,
  Wider Galaxies and Drift, Verdant and Crown Futures;
- prefab Battery Station and Outpost Refinery on Luna;
- starting gear kits, Field Promotion, Broker's Favour and Earth Remembers.

---

## Development

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q                      # unit tests + scripted headless playthrough
python main.py --smoke-test --screenshots shots/   # drive every scene and save screenshots
```

```
deepcycle/
  app.py            window, main loop, scene stack, toasts, autosave, CLI
  sim.py            freighters, mass drivers, gates, drones, refinery, market, contracts, rebirth
  state.py          persistent game state, stat aggregation, save/load
  skilltree.py      procedural 1,789-node constellation + meta-constellation
  smoke.py          scripted playthrough used by CI on Windows and Linux
  data/             ores, planets, galaxies, workshop catalogue, relics, megaprojects
  world/            terrain generation, procedural tile art, rig physics, particles
  scenes/           title, mining (+ build mode), terminal (9 tabs), constellation
  assets.py         fonts + procedural audio: SFX, generative music, voice synth
  world/drones.py   field drones (BFS pathing, laser mining, depot runs)
  world/structures.py  outpost placement, foundations, sprites
  data/lore.py      the 48 narrative logs
```
