# `concorde-chasing-sun` — 协和逐日

## Creative Request / 创意任务说明

请使用 Blender 4.x Cycles 制作一部名为「协和逐日」的电影级 3D CG 动画宣传片，带有浓厚的 1973 年代感，真实还原 1973 年 6 月 30 日协和 001 号原型机（`F-WTSS`）以 2.05 马赫在 17,000 米平流层追逐日全食本影、创下人类史上最长 74 分钟连续日全食观测纪录的传奇壮举。

重点打磨协和 001 飞机的高精度建模、1970 年代的机械质感与平流层光影细节、超音速飞行的速度感、电影级运镜与节奏卡点转场设计，以及超音速客机与日全食日冕同框的史诗震撼感。

视觉上，将 1973 年温暖的柯达彩色胶片质感与极高空冷峻、清澈、深邃的平流层摄影融合在一起。从加那利群岛烈日下微微扭曲的跑道空气、白色机身上的法英原型机涂装、低垂的机鼻与橙蓝色加力尾焰开始，穿过迎面涌来的金色积云，在音障凝结云爆开的瞬间进入高速巡航。随后，月球本影像一片巨大而寂静的海洋，从撒哈拉金色沙丘的尽头涌来，吞没机翼上的最后一缕阳光。平流层的天顶变成幽深的紫靛色，弧形地平线燃起一整圈橙红色的暮光，银白色日冕在黑色月轮周围舒展开来。镜头从协和的腹部与右侧三角翼下方缓缓掠过，将人类制造的超音速飞行器与太阳最隐秘的光芒收进同一个画面。最后，钻石环重新点亮机身，协和驶向辽阔、宁静的金色天际。

按 Jonah Marais《SLOW MOTION (CASTLE. Remix)》的 `104 BPM`、`F minor` 节奏、情绪弧线、慢镜头 Breakdown 与双 Drop 卡点结构，自主编排 1 分 45 秒（`105.0s`）全片。以纯离线、确定性的 Python/NumPy 合成与画面精准同步的 105.0 秒立体声电子电影配乐与航天音效。零外网下载、零版权素材依赖，保证 `bash render.sh` 离线盲测通过。

画质优先，不限 token 与代码量。请充分投入建模、材质、灯光、大气、运镜、配乐、渲染测试与逐帧校验，直到成片在大银幕上也能够令人信服。

**前有夸父逐日，后有协和追日。人类曾飞得那么快，只为了让时间慢一点。**

Carry that thought through every department of the film. Leave it unspoken.

---

## 1. The commission

From an empty workspace, direct, build, score and finish **协和逐日**. **Fast × Slow.** Four turbojets burn ferociously to buy minutes of quiet. As the aircraft accelerates, the camera grows calmer. At the climax the machine hangs almost still while hundreds of metres of Earth pass beneath it every second. Make the purpose and achievement of this flight clear through machinery, geography, light and musical time.

**Quality-first, unconstrained-tokens production.** Invest freely in code, geometry, optics, original sound, photographic realism, temporal stability and repeated refinement for the big screen.

| Property | Required result |
|---|---|
| Task identifier | `concorde-chasing-sun` |
| Film | 协和逐日 / Concorde Chasing the Sun |
| Root entrypoint | Executable `render.sh`, invoked with `bash render.sh` |
| Finished movie | `out/final.mp4` |
| Image production | Original procedural 3D scenes rendered in Blender 4.x Cycles |
| Resolution | Exactly `1920 × 1080`, square pixels, full-frame 16:9 |
| Frame rate | Exactly `24/1` fps, constant |
| Duration | Exactly `105.000 s` |
| Frame range | `frame_start = 1`, `frame_end = 2520`, inclusive |
| Image count | Exactly `2,520` unique rendered beauty frames |
| Delivery video | H.264, high-quality progressive `yuv420p`, limited-range BT.709 |
| Delivery audio | Original stereo AAC, preferably `48,000 Hz`, continuous throughout the piece |
| Musical clock | `104 BPM`, 4/4, F minor, 182 quarter-note beats |
| Closing fade | Only `104.200–105.000 s`, corresponding to the final `f2501–2520` assembly region |
| Execution | Deterministic, headless and offline. Each frame can be rendered independently. |

Use `"${BLENDER:-blender}"`, `"${PY:-python3}"` with NumPy, `ffmpeg` and `ffprobe` on PATH. Supply fallbacks for optional Pillow and SciPy. All references are here. Generate everything locally in code, including lettering, terrain, textures, stars, effects and sound. Blender primitives, bundled font, nodes, rendering and installed color transforms are available.

**Offline from a clean shell.** No network, services, installs, system changes, vendoring, hidden binaries, external assets, generative AI media or prior renders. No imported scenes, models, imagery, HDRIs, maps, fonts, recordings, samples or stems. Take only tempo, key and emotional structure from the named track.

## 2. The intercept

**30 June 1973 · Saros 136.** One of the twentieth century’s longest total eclipses. A stationary observer in Niger could have at most about **7 minutes 4 seconds**. French prototype 001 met the shadow within roughly a second of prediction and stayed inside for **74 continuous minutes**, about ten times as long. A machine built to save passengers time gave scientists more of it.

At `17,000–17,700 m`, above much of the scattering air, Mach 2.05 means roughly `2,150–2,200 km/h`. The shadow runs `2,200–2,400 km/h` along this stretch, varying with position. Track width ≈ `256 km`.

| Mission time, UTC | Historical situation | Required cinematic evidence |
|---|---|---|
| Before `10:08` | Las Palmas, Gran Canaria, Canary Islands | Atlantic heat, runway, prototype livery, preparation of aircraft and scientific equipment |
| `10:08` | Precisely timed departure | Four-engine reheat, rotation, undercarriage unloading and retraction |
| `10:08–10:53` | Climb from the Atlantic toward North Africa | Cloud penetration, nose and visor lock, transonic acceleration, dry supersonic cruise, Sahara below |
| `10:53` | Interception over Mauritania | Racing shadow, last photospheric light, prolonged Second Contact, emerging corona |
| `10:53–12:07` | Mauritania → Mali → Niger → Chad | Seventy-four minutes inside the umbra, high-altitude instruments working, white airframe under silver and amber illumination |
| `12:07` | Third Contact over Chad | Returning beads, exit diamond ring, sunlight spreading across the aircraft, shadow departing eastward |
| Toward `12:40` | Descent toward Fort-Lamy, present-day N'Djamena | Aircraft settling into the light beyond the eclipse, flight continuing into the distance |

Keep three clocks. Screen time drives cuts, camera, shutter and score. Mission time preserves geographic order, aircraft configuration, eclipse phase and broad light. Local action time shapes individual motions. Remap it forward through slow motion, preserving direction, mechanical causality and relative shadow travel. Never apply mission compression indiscriminately to clouds, stars or instruments. Treat prolonged Second and Third Contact as roughly seven and twelve mission minutes respectively in this interpretation. Let the Moon barely move.

## 3. Visual reference and cinematography

### One negative, two temperatures

Imagine warm, restored 1973 Kodachrome and a contemporary high-altitude large-format camera sharing the same negative. Retain the intimate material reality of the first and the extraordinary spatial clarity of the second. The film should feel discovered in an aerospace archive and photographed again with impossible access.

- **I–II · Atlantic gold.** A pale concrete joint dissolves in heat. Warm yellow sea light grazes the enamel from below, cool sky sculpts it from above. Vermilion, French blue, black mask. Incandescent orange in the cockpit, electric blue inside the transparent amber of reheat.
- **III · The high frontier.** Cloud shadows cool. From a fine turquoise seam, rise through royal cobalt into bruised indigo. Ochre dunes, pale salt basins, separated cloud decks. Read the thinning air in a sharp distant shadow and a hard highlight running along chine and leading edge. Hold the tiny silver machine in extraordinary clarity.
- **IV · The theft of daylight.** Blue-purple rolls across bright sand and cloud tops. Color drains from the near ground while one strip of gold clings to the fuselage. Enamel cools, red deepens, the limb catches fire. The cockpit becomes a little room of amber light.
- **V · The crown.** Charcoal Moon against velvet violet-black. Fierce silver border, long uneven brushed streamers, fine plumes, ruby loops and a few crisp points. Earth nearly disappears. A whole sunset burns around its curve. Silver above, amber-violet on belly and intake lips.
- **VI · The return.** One point of white-gold on the opposite limb. Light discovers an edge, one bezel, a wing, then the whole aircraft. Gold floods the dark side. Violet opens into royal blue as the oval moves on alone.
- **VII · The long exhale.** A white dart dwindles in turquoise and gold. Earth recovers its scale. The motif from the dim cockpit returns without urgency. Hold long enough to feel the distance.

Convert these sRGB references to scene-linear for shaders. Let light carry the grade. Preserve tricolor identity, avoid uniform teal shadows and orange highlights.

| Material or region | Color direction |
|---|---|
| Heat-reflective aviation white | `#EBEAE6`, warm off-white in daylight |
| French cobalt | `#1B3B7A` |
| Vermilion prototype accents | `#C8282B` |
| Windscreen anti-glare paint | `#171C20` with a slightly worn charcoal edge |
| Cockpit panel enamel | `#3D4549` to `#596164` |
| Incandescent instrument light | `#F4AE58` with deeper red-orange recesses |
| Sunlit Sahara | `#C98F52`, `#DBB273`, `#E5C58E` |
| Stratospheric cobalt | `#143A78` toward `#142346` |
| Totality zenith | `#100E25` toward `#151630`, retaining a dark violet-blue floor |
| Umbra ground | `#141528` with restrained cool relief |
| Horizon fire | `#E87532`, `#C94F42`, `#A45A76`, `#644D83` |
| Inner coronal silver | Cool, nearly neutral high-dynamic-range white |
| Chromosphere and prominences | Saturated ruby, deep crimson and localized pink-red |

### Six signature camera movements

Horizontal 36 mm sensor, **24–135 mm**. Stage physical lens distances for full 16:9. Motivate acceleration, settling and handoff.

1. **Tarmac compression · 85–135 mm.** Dolly low and sideways through heat and rubber parallax. Stack needle, lowered nose, tall legs, thick lips and fin into imposing industrial architecture. Reveal by degrees. Hold the registration and emblem.
2. **Analog observation · 35–50 mm.** Inside the narrow pressure hull, slip past dark panel metal, a hand on four throttles, round glass and roof mounts. Transfer focus through real occlusion without masking the action.
3. **Afterburner chase · 24–28 mm.** Aft and outboard of starboard, sight forward and inward through the thrust gap. Let stripes rush past and the horizon fall with rotation. Tiny deterministic buffet through acceleration dies into glassy cruise.
4. **Velocity-ramped sweeps · 35–50 mm.** Orbit on a continuous spline with moving target and independent angular speed. Build to Drop 1, measure the Sahara, float into half-time. Let the eye inspect the machine while the planet races past.
5. **“协和逐日” dolly · 28–35 mm.** From beneath and just behind the starboard ogive, look steeply up. A deep rounded belly edged in sunset. Let the silver crown unfold clear of the leading edge. Give both silhouettes air and time.
6. **Stratospheric retreat · 135 mm.** Answer the opening with a stately pullback compressing atmospheric layers. Let bank, curved limb and a travelling cloud bank sustain quiet motion as the camera settles.

### Wordless recurring motifs

Match screen position, shape, motion or a highlight across cuts. Draw no symbols.

| Motif | First appearance | Development | Resolution |
|---|---|---|---|
| Droop-snoot | Nose lowered beside the runway | Visor slides and mechanism raises under load | Long, uninterrupted `0°` needle profile in supersonic flight |
| Machmeter | Needle resting near zero | Physical acceleration and transonic condensation | Needle steadies at `2.05` while the world slows |
| Five quartz portholes | Atlantic sunlight catches the bezels | Instrument tubes align beneath them | Ghostly silver light and amber laboratory reflections meet in the glass |
| Light on white Alclad | Warm enamel and sharp sunlight | Moving edge of lunar shadow | Silver corona, then the return of molten gold |
| Circles and apertures | Mechanical instrument glass | Quartz pressure window | Black Moon, diamond ring and corona |
| Turbine voice | Distant spool and mechanical switches | Four-engine reheat and pressure impulse | Thin, calm slipstream beneath a resolving chord |

### Six signature transitions

- **On-beat cuts.** Change scale, lens or viewpoint decisively. Match direction and physical state. Guard the shutter.
- **Volumetric cloud wipe · f550–562.** Conceal altitude and viewpoint change under six to eight frames of true dense mist. Clear to the nose against deeper sky.
- **Mach-1.0 shock-cone impact · f667.** Vapor blooms around the waist on Drop 1 and tears away aft.
- **Umbra sweep · f1110.** Continuous moving shadow and slow-motion ramp in one unbroken camera move.
- **Diamond Ring light bridges · f1441 & f1996.** Actual contacts, local bloom and travelling reflections carry the composition change.
- **Porthole-to-spine push · f1719–1829.** Follow a scientific sightline from amber through quartz into dorsal silver.

## 4. One clock for picture, animation and sound

First write `timing.py`, importable in both interpreters. Centralize beats, intervals, event manifest, cuts, time warps and sample conversion.

```python
from fractions import Fraction

FPS = 24
FIRST = 1
LAST = 2520
DURATION = Fraction(105, 1)

BPM = 104.0
BEAT = Fraction(60, 104)       # 15/26 second
BAR = 4 * BEAT                # 30/13 seconds
BEAT_S = float(BEAT)
BAR_S = float(BAR)

SAMPLE_RATE = 48000
TOTAL_SAMPLES = 5040000

def picture_time(frame):
    return (frame - 1.0) / FPS

def beat_time(beat):
    return Fraction(beat) * BEAT

def beat_sample(beat):
    return round(beat_time(beat) * SAMPLE_RATE)

def frame_sample(frame):
    return round(Fraction(frame - 1, FPS) * SAMPLE_RATE)
```

- One quarter note is `60/104 = 15/26 = 0.576923076923… s`.
- One 4/4 bar is `240/104 = 30/13 = 2.307692307692… s`.
- One beat occupies `180/13 = 13.846153846…` video frames.
- Every 13 beats occupy exactly 180 frames and 7.5 seconds.
- Twenty-six full bars occupy exactly 104 beats, 1,440 frames and 60 seconds.
- **The first downbeat of Bar 27, Beat 104, is exactly `60.000000 s`, frame `1441`, sample `2,880,000` at 48 kHz.**
- Full score = `182.000 beats = 45.5 bars = 105.000 s = 2,520 frames`.
- The first 44 bars end at `101.538461538… s`. The resolving tail occupies the last 1.5 bars.

Zero-based beats, one-based bars and frames. PTS 0 at `f1`, `2519/24` at `f2520`, displayed through 105 s. No frame 2521.

### Locked shot map

Half-open time intervals below are rounded for display. Compose on absolute rational beats, never accumulated rounded durations. **Inclusive frames own picture.** Sync foley to the designated frame. Beat 48 at `27.692307692… s` leads `f667` at `27.750000 s`. Shape bass attack into crack and expansion across the offset. Likewise approach `f1110` and `f1996`. **Bar 27 / Drop 2 = 60.000 s = Frame 1441 EXACT**. Shot 08 owns the downbeat, Shot 09 sustains it.

| Act | Shot | Bars | Beats | Musical interval, seconds | Inclusive frames | Actual picture interval, seconds |
|---|---:|---|---|---|---|---|
| I | 01 | 1–3 | 0–12 | `0.000000–6.923077` | `1–167` | `0.000000–6.958333` |
| I | 02 | 4–6 | 12–24 | `6.923077–13.846154` | `168–333` | `6.958333–13.875000` |
| II | 03 | 7–9 | 24–36 | `13.846154–20.769231` | `334–499` | `13.875000–20.791667` |
| II | 04 | 10–12 | 36–48 | `20.769231–27.692308` | `500–666` | `20.791667–27.750000` |
| III | 05 | 13–16 | 48–64 | `27.692308–36.923077` | `667–887` | `27.750000–36.958333` |
| III | 06 | 17–20 | 64–80 | `36.923077–46.153846` | `888–1109` | `36.958333–46.208333` |
| IV | 07 | 21–23 | 80–92 | `46.153846–53.076923` | `1110–1274` | `46.208333–53.083333` |
| IV | 08 | 24–26 | 92–104 | `53.076923–60.000000` | `1275–1441` | `53.083333–60.041667` |
| V | 09 | 27–31 | 104–124 | `60.000000–71.538462` | `1442–1718` | `60.041667–71.583333` |
| V | 10 | 32–36 | 124–144 | `71.538462–83.076923` | `1719–1995` | `71.583333–83.125000` |
| VI | 11 | 37–41 | 144–164 | `83.076923–94.615385` | `1996–2272` | `83.125000–94.666667` |
| VII | 12 | 42–45 plus half of 46 | 164–182 | `94.615385–105.000000` | `2273–2520` | `94.666667–105.000000` |

Assert each frame in `f1..2520` belongs to exactly one shot. The `f998` cut and `f1830` exterior continuation stay within Shots 06 and 10.

### Frame-specific cue ledger

Generate and assert these 48 kHz checkpoints.

| Cue | Frame | Picture PTS | Sample index | Required lock |
|---|---:|---:|---:|---|
| Opening image | 1 | `0.000000` | `0` | Aircraft already readable, first sustained tone |
| Interior entry | 168 | `6.958333` | `334000` | Analog close-up, rhythmic pulse established |
| First toggle | 194 | `8.041667` | `386000` | Lever movement and short metal click |
| Second toggle | 222 | `9.208333` | `442000` | Reheat preparation and detent |
| Ignition | 334 | `13.875000` | `666000` | Four reheat cores become visible, ignition impact |
| Arp lift | 444 | `18.458333` | `886000` | Rotation and octave lift |
| Cloud wipe begins | 550 | `22.875000` | `1098000` | Mist enters the lens |
| Cloud wipe clears | 562 | `23.375000` | `1122000` | New nose-side composition becomes legible |
| Pre-drop breath | 652 | `27.125000` | `1302000` | Musical vacuum, one tension tick |
| Mach-1 impact | 667 | `27.750000` | `1332000` | Pressure crack, visible vapor cone |
| Dry thrust established | 709 | `29.500000` | `1416000` | Reheat gone as Mach 1.7 is reached |
| Cruise cockpit | 888 | `36.958333` | `1774000` | Machmeter and nose temperature |
| Umbra reveal | 998 | `41.541667` | `1994000` | Shadow visible across terrain |
| Breakdown | 1110 | `46.208333` | `2218000` | Shadow sweep, velocity ramp, cavernous swell |
| Contact study | 1275 | `53.083333` | `2548000` | Camera takes the upward sightline |
| Beads | 1330–1390 | `55.375000–57.875000` | `2658000–2778000` | Breaking crescent and chromospheric light |
| Flash lead-in | 1429 | `59.500000` | `2856000` | Last crystalline rise |
| **Drop 2** | **1441** | **`60.000000`** | **`2880000`** | **Diamond and crown, Bar 27 downbeat** |
| Sustained crown | 1442 | `60.041667` | `2882000` | Low-angle hero reveal, sub impact body |
| Climax fill | 1663 | `69.250000` | `3324000` | Melodic and drum turn |
| Observatory | 1719 | `71.583333` | `3436000` | Amber cabin, mechanical ticking |
| Dorsal exit | 1829 | `76.166667` | `3656000` | Clear of quartz, same aperture behind |
| Shadow race | 1830 | `76.208333` | `3658000` | Exterior tracking resumes |
| Third Contact | 1996 | `83.125000` | `3990000` | Returning diamond and radiant transient |
| Gold established | 2080 | `86.625000` | `4158000` | Wing, fin and nose illuminated |
| Drums resolve | 2106 | `87.708333` | `4210000` | Floating chords take over |
| Final retreat | 2273 | `94.666667` | `4544000` | 135 mm departure |
| Closing region | 2501 | `104.166667` | `5000000` | First frame whose display interval intersects the fade |
| Exact audio fade start | — | `104.200000` | `5001600` | Exponential master release begins |
| Last image | 2520 | `104.958333` | `5038000` | Fade reaches black by the end of this frame |
| End boundary | — | `105.000000` | `5040000` | Exact end of picture and sound |

## 5. Observable Action / Visible-Proof Table

Expand this plan in `DESIGN.md` with actual control points, landmarks, screen positions, focus distances and review frames. Every action needs a visible beginning, process and result. Recompose any hidden mechanism.

### 5.1 The locked twelve-shot storyboard

| Act and shot | Bars, beats, time and frames | Visible start → motion and process → visible end | Lens, camera spline and transition | Score and sound |
|---|---|---|---|---|
| **I · 01. Las Palmas** | B1–3, b0–12, `0.000–6.923 s`, `f1–167` | Begin at runway height with sunlit concrete, a loaded tire and a moving heat shimmer. Reveal the extraordinary length and narrowness of `F-WTSS`. The nose is visibly lowered, visor recessed, gear tall and extended. The angular intake, tricolor fin, `CONCORDE` title and `Eclipse 73` emblem enter an intelligible arrangement. A subtle rise reveals the upper line of quartz glints. End on the visual relationship between cockpit glass and observation ports. | `100 mm` low lateral dolly, within the `85–135 mm` telephoto family. Ease out of a foreground obstruction, reach a restrained cruising dolly rate, then settle. Use perspective compression and near-ground parallax. Open immediately on a finished picture. Hard match cut at `f168`. | Dark filtered Fm9 pad, muffled heartbeat on each bar's opening beat, distant turbine spool rising from approximately 1.2 to 2.2 kHz, muted runway air. |
| **I · 02. Prepare the observatory** | B4–6, b12–24, `6.923–13.846 s`, `f168–333` | Enter a dense slate-gray analog cockpit. Machmeter rests near `0.0`. A warm instrument reflection crawls over round glass. Four throttles advance. Reheat controls move with positive mechanical detents. Follow the line of a rack or a passing frame into the stripped laboratory. Bolted instrumentation, optical tubes, a metallic Dewar and the five roof apertures establish the mission. End looking upward along the active optical axis. | `45 mm`, small slider movement and measured focus transfer. Give the dials a readable hold, then travel behind a motivated dark panel edge or use one precisely guarded internal match cut to the cabin. No collision with the pressure shell. Cut decisively to exterior ignition on `f334`. | Closed eighth-note hats, muted root bass and pluck. Distinct toggle clicks at `f194` and `f222`. Raise the harmonic turbine bed and let the laboratory sound acquire a smaller acoustic space. |
| **II · 03. Four engines** | B7–9, b24–36, `13.846–20.769 s`, `f334–499` | All four Olympus 593 reheat cores ignite at the opening impact. Begin close enough to distinguish four separate hot exhausts inside two paired nacelles. Runway markings accelerate backward. The nose rotates, the main bogies unload, wheels leave the pavement, struts extend and the retraction sequence begins. Thin condensation strands peel from the loaded wing. End in a climbing rear-quarter view with believable clearance between tires and runway. | `24–28 mm` starboard chase. Accelerate the camera with the aircraft, keep the nearest nozzle off the frame edge, then widen the available space for rotation. A tiny, spatially coherent buffet enters with thrust. At `f500`, change to the climb viewpoint with a guarded movement match. | Driving sixteenth-note arp, snare on 2 and 4, broad ignition transient precisely at `f334`, four-engine roar, octave rise at `f444`, low-frequency takeoff weight. |
| **II · 04. The needle** | B10–12, b36–48, `20.769–27.692 s`, `f500–666` | Climb toward a sunlit Atlantic cloud bank. Gear folds completely into the bays. Doors close flush. The lowered nose remains visible until the cloud fills the view. Luminous density crosses the lens during `f550–562`. Emerge beside the cockpit. Show the hydraulic nose travel and the visor rising from its recessed position until the upper contour locks at `0°`. The sky has deepened. The last frames show an uninterrupted needle aligned for transonic acceleration. | Start at `28–35 mm`. Curve upward through a genuine volume. Hide the time and camera displacement inside the densest six to eight frames of the wipe. Emerge at `42–50 mm` with a clear side profile of the mechanism. Resolve the nose well before the barrier. Narrow the camera's movement during the pre-drop breath. Impact cut at `f667`. | Quarter-, eighth-, then sixteenth-note snare escalation. Pitch-rising synth and filtered airflow. Brief mechanical latch sound. Reheat follows the authorized flight-state windows. Withdraw most musical energy over `f652–666` for a single-beat intake of breath. |
| **III · 05. Through the barrier** | B13–16, b48–64, `27.692–36.923 s`, `f667–887` | A brief, irregular white condensation cone erupts around the waist of the ogival wing precisely on `f667`. It shears away and evaporates. The aircraft is already in needle configuration with gear flush. Through acceleration the hot thrust diminishes and all four reheat flames extinguish by Mach 1.7 near `f709`. The aircraft reaches dry Mach 2.05 cruise. Reveal the tricolor fin, paired nacelles, black mask and long wing curves against a deepening sky and golden Sahara. End with a clean, immaculate line of flight. | `35 mm` accelerating orbit, carrying the direction of the previous shot through the pressure impact. Move from aft-quarter toward the broadside and slightly above, exposing the wing planform. Smooth the camera progressively as sonic speed increases. End with glass-like stability. Guard the cockpit cut at `f888`. | First full future-bass drop. Pressure impulse, air-shear crack and falling `80→35 Hz` body at `f667`. Wide sidechained saws, sub, Reese and snare. Reheat roar gives way to the restrained stratospheric slipstream. |
| **III · 06. The rendezvous** | B17–20, b64–80, `36.923–46.154 s`, `f888–1109` | `f888–997` studies the Machmeter completing its travel and locking at `2.05`, with ram-air temperature `127°C`. Reflections turn subtly violet. At `f998`, reveal the world outside. The dark oval of the Moon's umbra is advancing across sunlit dunes and clouds. The aircraft banks onto the intercept line. A last golden strip remains on the white fuselage as the shadow approaches. | Cockpit `45–50 mm`, steady close slider with focus finishing on the pointer and dial markings. Guarded cut at `f998` to a `35–42 mm` high, wide view. A smooth descending arc brings the aircraft into the foreground and establishes the path of the shadow. Carry the exterior spline through `f1110` with continuous position, tangent and angular velocity. | Continue Drop 1 through Bars 17–18. Rhythmic fill at `f998`. Low-pass the anthem from approximately 12 kHz toward 700 Hz during Bars 19–20. Introduce an ominous planetary bass swell underneath. |
| **IV · 07. Slow motion** | B21–23, b80–92, `46.154–53.077 s`, `f1110–1274` | The Moon's shadow overtakes the aircraft. A moving boundary visibly travels across the white skin, nose, swept wing and tail. Warm desert noon collapses into cobalt-violet dusk. The red port light, green starboard light, white tail light and amber cockpit become newly visible. The ground is dark. Beyond it, the curved limb acquires a burning, continuous ring of sunset. End with the machine suspended in a world of two temperatures. | Continue the exterior movement from Shot 06. `35–45 mm` floating orbit. Decelerate smoothly across `f1110` to a half-time feel and then toward an almost weightless drift. Keep meaningful wing, horizon and terrain motion. No editorial jump at the entrance. At `f1275`, take the upward optical sightline with a deliberate match. | Drop the full drums at the breakdown. Maintain a 52 BPM perceived half-time pulse under the 104 BPM clock. Deep reverberant sub-swell, shimmering F-minor pads, glass-like bell harmonics and hushed slipstream. |
| **IV · 08. The last bead** | B24–26, b92–104, `53.077–60.000 s`, `f1275–1441` | Begin alongside the upper fuselage. Five machined quartz windows carry the rising silver light. The last hair-thin photospheric crescent breaks into uneven Baily's beads during `f1330–1390`. Ruby chromosphere and small looping prominences become legible beside the disappearing sunlight. One intensely bright bead survives. The diamond-ring flare builds during `f1400–1441`, with its final photographic crescendo during `f1429–1441`. At `f1441`, the crown reads through the last brilliant contact. | `35 mm` upward tracking composition, with a slow turn from the roof apertures toward the high Sun. Control the projected separation between the lunar limb and airframe. Let the camera settle as the bead reaches maximum intensity. Bridge to the low belly view in the light. Guard any discontinuous camera change at `f1442`. | Choir-like synthesized strings and ascending tension harmony. Increase low heartbeat and shimmer density. A crystalline swell opens from `59.5 s`. The full Bar 27 downbeat lands exactly at `60.000 s`, with the image on `f1441`. |
| **V · 09. Seventy-four minutes** | B27–31, b104–124, `60.000–71.538 s`, `f1442–1718` | The film's defining image. The last bead disappears and the black lunar disc opens above the razor-thin starboard ogive. Long pearly equatorial streamers reach into violet space. Polar plumes, red prominences and a handful of bright planets surround them. The aircraft carries a cool edge and warm lower reflection. Travel beneath the wing, revealing its thickness, droop, clamshell nozzles and underwing registration. Establish the fire-colored limb in the movement. Finish with the white spine leading the eye toward the observatory. | `28–32 mm` low-angle dolly-orbit at approximately `17,500 m`. Begin slightly aft, rise on a graceful tangent, preserve clear negative space around the corona, then drift outboard. Slow enough to contemplate, always moving. An extended interval must show the aircraft and unobscured corona simultaneously. Match into the cabin at `f1719`. | Maximum musical grandeur. Detuned supersaws, full drums, soaring octave melody and suspended synthetic choir. Initial sub body at `f1442` follows the exact downbeat. Fill at `f1663`. Keep the upper harmony clear of harsh glare frequencies. |
| **V · 10. Inside the shadow** | B32–36, b124–144, `71.538–83.077 s`, `f1719–1995` | `f1719–1829` begins beneath a glowing quartz window in the amber scientific cabin. The optical hardware and bezel grow large as the camera pushes upward. Pass through the same aperture into the silver light. Emerge above the dorsal spine. `f1830–1995` expands into high top-down and wingtip tracking across the dark Sahara. Airframe and lunar shadow run nearly together while the dunes stream beneath. The bright boundary ahead begins to separate from the aircraft. End with the first concentrated sign of returning light. | `35–45 mm` cabin approach with carefully measured focus travel. Transition through the aperture using a continuous ray or an optically hidden, shutter-guarded match. Widen toward `28–35 mm` exterior tracking and bank into a high oblique arc. Preserve orientation and motion through `f1829→1830`. Prepare the contact sightline before `f1996`. | Full rhythmic climax continues with melodic variations, stereo arpeggios and rhythmic laboratory shutter ticks. Open the acoustic space as the camera leaves the cabin. Final chorus lift through Bars 34–36 and a rising crystal overtone. |
| **VI · 11. Third Contact** | B37–41, b144–164, `83.077–94.615 s`, `f1996–2272` | The opposite lunar limb produces a new pinprick, then a radiant diamond ring. Beads, chromosphere and returning photospheric crescent develop during `f1996–2080`. Gold floods the nose, wing, pressure bezels and vertical fin. The zenith opens from dark violet into cobalt. The lunar shadow moves ahead eastward over Chad. The airframe remains clean, dry and fully supersonic during the contact. End on a machine released into daylight with the shadow receding in the distance. | `35–50 mm` three-quarter sweep, keeping the first flash spatially tied to the lunar limb. Use its localized intensity as the bridge into the illuminated aircraft composition. Ease toward a slower, more distant, high-angle observation. Cut to the telephoto release at `f2273` with a direction match. | Half-time kick and snare at the opening. A radiant major-leaning shimmer over Db and Eb bass. Drums peel away by `f2106`. Let warm reverberant harmony and the aircraft's thin continuous sound carry the return. |
| **VII · 12. The distance** | B42–45.5 elapsed bars, b164–182, `94.615–105.000 s`, `f2273–2520` | Begin with a bright white supersonic dart against the distant atmospheric limb. A gentle bank turns it away from the lunar track and toward Fort-Lamy. Its relative size declines. Cloud layers move at different rates. The receding shadow remains a distant geographical fact. The aircraft continues flying through the final unfaded frame. Only the final 0.8 seconds release the image to black and the sound to silence. | `135 mm` retreat with a long, stable sightline. Deliberately settle camera acceleration over the final approximately 1.2 seconds. Retain forward displacement, subtle bank and atmospheric movement. No freeze frame or trailing title. Apply the fade in assembly after auditing the unfaded sequence. | Tender F-minor piano-like synthesis, warm resolving Fm9 strings, distant Olympus resonance. Sustain through the last five-second window. Smooth master fade from exactly `104.200 s` through `105.000 s`. |

### 5.2 Secondary action visibility checks

Review these smaller actions in motion and at native image resolution. Give them room to occur.

| Action | Inspection region | Evidence required in the rendered picture |
|---|---|---|
| Prototype identity | `f1–167`, `f740–887` | Registration, horizontal tricolor flash, red-blue cheatline, short prototype tail and nose proportions |
| Roof conversion | `f80–167`, `f260–333`, `f1275–1360`, `f1719–1850` | Five distinct apertures with actual depth, curved glass and machined mounts, agreeing inside and outside |
| Throttle advance | `f180–265` | Initial lever position, travel, contact or mechanical actuation, final detent |
| Four-engine ignition | `f334–372` | Four individual exhaust cores and separated shock cells, correctly nested in two nacelles |
| Rotation | `f390–470` | Nosewheel unloading, main-gear contact, positive pitch, main-wheel lift and continuing climb |
| Gear retraction | `f455–550` | Extended strut, wheel movement, bogie folding, disappearance into bays, final closed doors |
| Nose transformation | `f550–650` | Lowered profile, hinge movement, visor travel, flush alignment, final uninterrupted contour |
| Transonic condensation | `f667–700` | Rapid formation, partially transparent moving density, sheared wake and disappearance |
| Reheat shutdown | `f680–725` | Declining hot cores, darkness returning to the nozzles, remaining heat shimmer, no sustained flame |
| Cruise instruments | `f888–997` | Mach pointer visibly settles at `2.05`, temperature reaches `127°C`, reflections remain legible |
| Shadow approach | `f998–1109` | Sunlit relief, advancing dark geographical boundary, distance shrinking to interception |
| Shadow crossing | `f1080–1200` | Different parts of the airframe change illumination at different times, continuous light and camera movement |
| Second Contact | `f1275–1441` | Crescent fractures into beads, a last intense point survives, chromosphere and corona emerge |
| Crown | `f1441–1718` | Legible circular occulter, three levels of coronal structure, asymmetric streamers and an identifiable, lit Concorde |
| Window transit | `f1719–1829` | Same aperture and frame geometry, optical axis maintained from cabin to outside |
| Co-motion | `f1830–1995` | Ground travels rapidly while aircraft and broad shadow remain nearly aligned |
| Third Contact | `f1996–2080` | Light reappears on the appropriate limb, spreads over the aircraft, full daylight recovers |
| Release | `f2106–2520` | Shadow departs, aircraft banks and recedes, final movement persists through the intentional fade |

The audience should be able to distinguish takeoff, transonic acceleration, dry supercruise, penumbral darkness, full totality and the return of sunlight with the audio muted.

## 6. Concorde Prototype 001 · F-WTSS

Build one inspectable master for every scale from telephoto silhouette to quartz macro. All detail levels share stations, pivots, windows, finish and registration.

| Feature | Production target |
|---|---|
| Airframe | French-built Concorde prototype `001`, registration `F-WTSS` |
| Program | Sud Aviation / Aérospatiale and British Aircraft Corporation |
| First flight | 2 March 1969 |
| Mission configuration | June 1973 eclipse observatory |
| Prototype overall length | Approximately `56.24 m` |
| Later production reference length | Approximately `62.10 m` |
| External fuselage width | Approximately `2.88 m` |
| Wingspan | Approximately `25.6 m` |
| Reference wing planform area | `358.25 m²` |
| Overall height on gear | Approximately `12.15 m` |
| Wing | Sculpted ogival double-delta with six elevons |
| Horizontal tailplane | None |
| Engines | Four Rolls-Royce / SNECMA Olympus 593 turbojets |
| Nacelle arrangement | Two paired rectangular underwing engine installations |
| Main gear | Two four-wheel bogies |
| Nose gear | Twin-wheel |
| Scientific apertures | Five flush quartz observation ports along upper fuselage |
| Cruise | Mach `2.05`, approximately `17,000–17,700 m` |
| Nose temperature | Approximately `127°C` at high-speed cruise |

Use the short `56.24 m` geometry, early visor and short tailcone within the `56.24–62.1 m` family. Height measures runway to fin tip.

### Stations and loft

Right-handed metres. Suggested world east +X, north +Y, up +Z. Aircraft starboard +X, nose +Y, up +Z. Root near mass center. Station `s` increases aft from raised nose tip along −Y. Expose named camera and audit transforms for the following.

- Nose tip, hinge, visor pivot/slider, windshield corners. Nose axle, main pivots, bogie centers and wheel contacts.
- Wing root, ogee inflection, drooped tips, elevon hinges. Four intake axes and nozzle exits, two splitter axes. Fin root leading edge, tip, rudder hinge, tailcone end and bumper.
- Five port centers, normals and interior clear limits. Machmeter center and pointer tip, temperature gauge and throttles. Eclipsed Sun vector, limb contact point, shadow center and local horizon.

Loft dense smooth sections varying centerline, width, upper/lower radii and double-bubble profile. Carry one unbroken horizon reflection down the compound needle, cockpit sill, fuller crown, narrow tube, root fairing, subtle keel and rounded belly. Taper into a short drag-chute fairing with lower bumper housing and white tail light. Give the pressure hull thickness, real cockpit and port openings, glass edges, seals and space behind.

### Ogival double-delta wing

Fit a smooth S-curved leading edge from `76°–80°` inboard strake to `55°–60°` outer sweep. Shape both drooped tips over real span. Start in metres with this illustrative net, then refine for silhouette, structure and area.

| Half-span `x` | Leading-edge station `sLE` | Trailing-edge station `sTE` |
|---:|---:|---:|
| `0.00` | `13.48` | `47.10` |
| `1.44` | `19.58` | `47.10` |
| `2.60` | `24.78` | `47.10` |
| `4.40` | `30.98` | `47.10` |
| `6.40` | `35.23` | `47.10` |
| `8.80` | `39.08` | `47.10` |
| `10.80` | `41.98` | `47.00` |
| `12.20` | `43.68` | `46.50` |
| `12.80` | `44.53` | `45.60` |

Raw two-sided trapezoids give `358.154 m²`. Check shape-preserving spline derivatives for kinks and integrate again toward `358.25 m²`.

```python
area = 2.0 * integral_over_halfspan(sTE(x) - sLE(x))
```

Loft upper and lower surfaces independently. Vary camber, twist, chordwise curvature, center height and thickness ratio smoothly. Use cosine spacing to concentrate chord samples at the fine radiused leading edge and tapered rear recesses. Catch a running highlight. Blend roots into lower hull around real bay and nacelle clearances. Test high plan view and grazing underside. Reject a triangular sheet.

Three separate elevons per side with finite trailing thickness, hinge gaps, axes and actuator fairings. Coordinate small pitch/roll deflections through rotation, bank and recovery. No tailplane. One tall swept fin with broad filleted root, substantial leading edge, thinning tip, panel divisions, hinge seam and small rudder corrections. Check root shadow and highlights in rear close-up.

### Droop-snoot and visor

Share the hinge region with the fixed windshield frame. Early metal visor with two narrow viewing slots. Start at `12.5°` nose droop with visor recessed. Move toward `5°` for takeoff or initial climb, then raise hydraulically and ease into the `0°` stop well before Mach 1. Show separate sliding or pivoting visor travel. Keep flush through Third Contact. The prototype could test greater droop. Fixed pivots and overlaps, mask, slots, radome and seams attached to their own parts. Check clearance throughout the shutter sweep. No scaling, morph or dissolve.

### Olympus 593

Two boxy rectangular underwing nacelles, each with thick crisp rounded lips, central vertical splitter, two deep dark throats, pivoted upper intake ramps, spill/relief doors, seams, fasteners and attachment fairings. Drive ramps and doors gradually by Mach from open breathing to controlled high-speed inlet. Couple four variable primary exits and paired secondary clamshell eyelids to altitude and power. Recess concentric hardware, seams, fairings and actuators. Vary heat tint, warm edge metal and light aft soot.

**Afterburners ON ONLY for takeoff and transonic acceleration (Mach 0.95 → 1.7). OFF in Mach 2.05 supercruise, totality and exit.** One function owns nozzle state, emissive density, extinction, distortion and sound.

| Flight stage | Visual engine state |
|---|---|
| Ground preparation through `f333` | Idle or accelerating turbines, dark nozzles, low heat shimmer, no afterburner cones |
| Takeoff beginning `f334` | Four distinct blue-orange reheat plumes ignite, with reproducible asymmetry and shock cells |
| Initial climb | Reheat tapers off after the takeoff demand, with a believable dry-thrust interval |
| Late Shot 04 near Mach 0.95 | Reheat returns for transonic acceleration |
| `f667` through approximately `f708` | Transonic passage and acceleration, visible hot cores diminishing toward cutoff |
| At Mach 1.7 near `f709` and thereafter | All four reheat contributions reach zero, including emissive density, orange leakage and reheat sound |
| Mach 2.05 cruise and eclipse | Dry nozzles, subtle refractive wake and a fine, nearly invisible exhaust disturbance |

Anchor layered translucent 3D fields to individual nozzles. Broken amber envelopes around blue cores, pressure cells fading aft with distinct seeded phase and spacing. Refract locally. Let only peaks bloom. Keep machinery visible. In darkness use horizon glints on dry lips.

### Tall retractable tricycle gear

Twin nose wheels, steering fork, oleo, torque links and lines. Two slender main struts with four-wheel bogies, rims, brakes and folding braces. Hinged thick primary and secondary doors with inner structure, dark detailed bays with bounced light, retractable tail bumper.

Loaded contact patches, compressed struts, wheel angle = distance / rolling radius. Unload nose first, pivot about grounded mains, adjust root height for pitch until lift. Then extend oleos, coast wheels, align bogies, fold legs inward and close flush. Test actual runway contact and full arc against bays, wing and nacelles. Verify stowage from below. No shrinking or hiding.

### Five scientific roof ports

Exactly five flush circular apertures through skin and liner along crown or slightly starboard, spaced clear of deck and fin. Crown-fit machined aluminum pressure bezels, flange, fastener circle, dark high-temperature seal, shallow inner ring and fused-silica quartz (`IOR 1.46`). Subtle curvature, low imperfect roughness, weak coat, optional edge frost, clear centers. Ray-test each instrument to sky for hull or duplicate backing. Atlantic glints become silver edges around reflections of corona, sky and lab. No luminous dots or domes.

### 1973 French-British livery

Gloss heat-reflective white fuselage top, wings and fin over light metallic aluminum belly and exposed hot zones. Red-blue window-line bands, matte black ahead of windscreen. Horizontal French tricolore flash above large `F-WTSS` on both fin faces, registration underwing. Forward `CONCORDE` with final E, Aérospatiale and BAC marks, `Eclipse 73` emblem beside or below with original eclipse-and-aircraft device. No carrier branding.

Generate fitted vectors, mesh decals, UV masks or local textures with built-in or custom glyphs. Check painted stroke, scale, spacing, readability on mirrored parts, shading, reflection and blur. No stretch, raised words, rectangles or coplanar fighting.

## 7. Flight deck and scientific cabin

**1970s analog cockpit.** Left pilot, right co-pilot, engineer at tall starboard rear station. Angle matte slate and charcoal panels in real depth. Recess distinct airspeed, altitude, vertical-speed and attitude dials behind curved glass. Black faces, thin rims, hubs, fasteners, luminous ticks. Vary diameter, scale density, depth, pointers and glints by function. Damped monotonic Machmeter follows flight from `0.0` to a readable, steady `2.05` with synchronized ram-air nose temperature `127°C`.

Central four-lever pedestal, labeled reheat detents, mechanical visor/nose selector, guarded toggles, annunciators, breakers and system banks. Period seats, webbing, headrests, worn arms, headset cords. Daylight through the compound windshield fades until amber-red incandescent backlighting dominates. Keep numerals readable behind travelling highlights. No modern displays.

**Temporary observatory.** The international team measures coronal brightness, white-light structure, infrared, chromosphere and airglow. Strip out passenger fittings. Show ribs, liner, floor rails, brackets, bolted feet, slotted aluminum angle racks and machined crossbars. Green curved oscilloscope glass with faint traces, analog banks, toggles, calibration knobs and plug-ins. Polished strapped cryogenic Dewars with insulated connections. Align stable adjustable mirrors, optical tubes, lens barrels and cameras beneath ports. Terminate bundled cables with natural bends. Clip headphones near amber-red work lights. Let silver from above travel over the brushed hardware.

Optional anonymous adult crew in period dress and silhouette. Natural seated posture, connected shoulders and gripping hands, heads clear of optics. For `f1719–1829` match tube axis, bezel depth, pane and adjacent spacing across the shell. Author near-plane changes only under optical cover. Never reveal empty hull.

## 8. Earth, atmosphere and moving shadow

### Las Palmas to the Sahara

Ground the Canary airfield in volcanic earth against a hint of blue Atlantic. Model broad pavement in metres. Layer slab variation and maintenance patches, directional rubber lanes, cracks and repairs along expansion joints, fine aggregate and scuffs. Subdued white markings, shoulder, drainage, sparse inset fixtures. Seat weathered structures, signs and lights with contact shadows. Low period hangar, tower or service vehicle for scale. No modern skyline. Evolve shallow heat distortion along grazing sightlines and behind active jets only. Match stripe speed, tire motion, ground shadow and height.

Build hundreds of kilometres of Sahara in near, middle and atmospheric depth. Low-frequency geology separates ochre dune seas, pale basins, dry channels, rough plateaus and dark hamada under broken cloud shadow. Bend prevailing winds around terrain with domain warping, asymmetric crests, secondary spacing and anisotropic roughness. Geometric relief casts shadows. Filter distant sand into radiance and roughness. At ≈600 m/s drive terrain by integrated travel. Fix noise to ground. Subtract any origin shift equally from aircraft, camera, clouds and terrain sampling.

### Curved Earth

For `R ≈ 6,371,000 m` and altitude `h`, horizon distance and dip are

```text
d = sqrt((R + h)² - R²)
```

```text
dip = acos(R / (R + h))
```

At `17,000 m`, ≈465 km and four degrees. The horizon lies beyond the 256 km shadow. Use sphere or analytical ray intersection, limiting tangent approximation `-(x² + y²)/(2R)` to bounded patches. Recover up and altitude precisely on CPU, bake near a local origin. Read curvature at 24–35 mm, subtler in telephoto. No fisheye arc or neon outline.

### Atlantic cloud wipe

Bound each volume with a subdivision-3 icosphere of radius `0.50`, scaled into an ellipsoid. Zero density beyond normalized `0.48`. Seed in stable object/world coordinates.

```text
r        = length(generated_position - 0.5)
body     = noise_3d(P, scale≈5.8, detail≈4–5) - 0.267 - 1.05*r
curl     = noise_3d(P, scale≈21, detail≈2–3) - 0.5
edge     = saturate((0.48 - r) * 12)
density  = base_density * edge * saturate((body + 0.54*curl) * 13.6)
```

Tune scale and density to camera distance. Start scattering anisotropy near `0.32`. Weak density-weighted sky emission can suggest multiple bounce, following sky and Sun. Keep bases dark and rims bright. Wind-shear overlapping clusters of differing aspect, height and phase. Leave clear channels. No visible envelopes, identical balls, cards, flat masks or scene-wide boxes.

Use a smaller thin entry volume, opaque core and thinning exit. Match broad luminance and flow through displacement. Watch all `f540–575` in motion. Leave cruise air clear. Let lower cloud tops keep gold briefly after nearby ground darkens according to altitude.

### Condensation

At `f667` visualize transient humidity near the thick wing and waist. Use bounded aircraft-local distance to a distorted expanding cone, dense near the pressure surface. Interrupt with nose, wing and nacelles. Add coherent turbulence and thin loaded-wing vortices. Peak fast, show machinery through vapor, shear aft and evaporate. No rigid ring, graphic shock, permanent shock cloud or contrail.

### One sky

Shape-preserving continuous controls bind World, lamps, clouds, haze and eclipse to altitude, phase, visibility and normalized solar direction. Azimuth clockwise from north.

```python
sun_dir = (
    cos(elevation) * sin(azimuth),
    cos(elevation) * cos(azimuth),
    sin(elevation),
)
```

Sun high at `60°–76°` during observation. Evolve with mission time through cuts. Aim one `SUN` for direct light and shadows, `0.53°` visible diameter, lamp angle `0.56°–0.62°`. Separate brilliant visible features via `ShaderNodeLightPath` for camera and selected glossy/transmission paths. Keep direct energy with lamp and broad sky.

```python
world.cycles.sampling_method = 'MANUAL'
world.cycles.sample_map_resolution = 256
```

Allow verified `128–256` map resolution. Use view dot local up and solar direction for zenith, horizon, wide forward scatter, narrow aureole, airlight, earth bounce, eclipse and twilight. Start lower hemisphere bounce near `0.18` in darkness. Calibrate on enamel.

### Shader-attached Beer–Lambert haze

End distant surface graphs with one immutable airlight group. For lower Atlantic air start with

```text
d = max(0, ray_distance - clear_zone)
T = exp(-optical_depth)
surface_seen = T * surface_radiance + (1 - T) * airlight
```

```text
beta = 2.5e-5 + 8.0e-5 * (1 - abs(view_direction.z))^4.2
optical_depth = d * beta
```

Clear the first `35 m` near tarmac or blend from hundreds of metres to several kilometres. Reduce stratospheric scatter substantially, accounting for denser downward paths. Gate to camera via `LightPath`, optional weaker glossy response. Preserve diffuse and shadow transport. Never double-haze World or clouds.

Bake uniforms into translation-only Empties with stable parenting, unit scale and no rotation. `Geometry.Position - TextureCoordinate.Object` recovers translation. Store airlight RGB × `8192` in one, visibility distance in another’s X. Undo scaling inside the group. No per-frame graph rebuild or recompilation.

### Racing lunar umbra

Move one track-aligned projected ellipse or cone intersection WNW → ESE across curved Earth. Evaluate at terrain, cloud and aircraft heights under steep solar projection. Account for perspective and relief. Use smooth distances with separate widths for broad dusk and sharper entry. Sunlit sand loses warmth and contrast through penumbra, crosses a blue-violet edge, retains faint relief and scatter inside. Distant air stays lit.

Keep sunlit ground to measure approach. Around `f1110` stage a slow nose-to-tail passage coherent with the approaching edge using controlled penumbra on a blocker or local direct-light attenuation. No global multiplier, wall or floating plate. Dunes and clouds stream back under near co-motion. At Third Contact the bright edge catches up and darkness pulls ahead.

## 9. Total solar eclipse at 17,000 m

### Surround

Leave scattered light in the cosmic violet-indigo zenith, never flat `#000000`. Make the Moon darker still with at most a blue-gray Earthshine floor. Resolve Venus, Mercury and Saturn among sparse bright stars. Vary temperature and brilliance, tiny photographic cores only on peaks. Anchor celestial directions, fade with sky brightness, filter angular kernels or tiny geometry to stable footprints. No random twinkle, fantasy star fields, extra planets, galaxies or aurora.

Wrap the true curved horizon in **360° of sunset**. Let a thin light escape beyond the dark land, layering burnt orange and amber through crimson, dusty rose, magenta and violet with altitude, azimuth and haze. Keep the ring reflected even when looking up.

### Angular geometry

Independent normalized Sun and Moon directions. For view `v`, solar axis `s` and tangent basis `e1,e2`, use the forward solar plane.

```text
u = dot(v, e1) / max(dot(v, s), epsilon)
w = dot(v, e2) / max(dot(v, s), epsilon)
r = sqrt(u*u + w*w) / tan(solar_angular_radius)
theta = atan2(w, u)
```

Slightly larger apparent Moon. One signed contact coordinate drives separation and overlap continuously. Keep real half-degree scale where possible. For hero readability at 1080p allow documented modest optical enlargement or matched celestial view. Scale disc, Moon, beads, chromosphere and streamers together around the physical direction. Never screen-lock or inflate the Moon alone. With a steep rectilinear 28–35 mm sightline show Concorde and clear crown together at length. Reveal the limb through the same movement and its reflections without bending geography.

### Prolonged contacts

Seed fine continuous multiscale lunar topography in angle and preserve it at both contacts. Peaks block the shrinking photosphere while valleys transmit it. Intersect the masks to break the crescent into irregular Baily's beads varying in size, brightness and spacing. Extinguish in physical order during `f1330–1390` and the approach to the final bead. Expose a hairline ruby-crimson to magenta chromosphere just beyond the photosphere. Local pink-red prominence loops, arcs and magnetic threads of varying thickness and opacity survive occultation.

The Diamond Ring joins a final finite photospheric point to the inner crown. Peak linear radiance locally, with tight halo and brief warm glints. Intensify through `59.5–60.0 s` while preserving dark Moon and silver structure at the downbeat. Remove direct photosphere for the sustained hero. Reverse on the opposite limb at `f1996`, spark to chain to crescent to broad sunlight. No white frame, exposure switch, sparkle graphic or permanent flare.

### Declining Solar Cycle 20

Build a dipole legible wide and cropped.

1. **K-corona.** Hard inner edge, finely radial pearly silver-white, varying azimuthally with steep falloff.
2. **Equatorial helmet streamers.** Asymmetric curved petals reaching `3–5 solar radii` from center. Vary angle slowly with radius. Taper changing widths and bright stalks into correlated filaments and dark gaps. Different lengths, directions and densities on either side.
3. **Polar plumes.** Fine, softer brush rays fan locally from multiple limb points.

Use angular filament shaders, shaped HDR emission or masked 3D shells. Preserve occlusion and any necessary depth.

```text
K(r,theta)   = inner_profile(r) * varying_limb_brightness(theta)
S(r,theta)   = sum of asymmetric curved streamer envelopes
P(r,theta)   = polar_envelope(theta) * fine_fanning_filaments(r,theta)
C            = K + S + P
visible      = C * outside_lunar_limb * atmospheric_visibility
```

Mask every layer with the moving lunar limb. Keep the center clean. Reject uniform annuli, regular spokes and pasted discs. Compare before and after glow. The unglared crown must stand alone.

Separate camera, controlled glossy reflections and verified windshield/quartz transmission via `ShaderNodeLightPath`. For non-light corona, horizon, haze and decorative emitters use

```python
material.cycles.emission_sampling = 'NONE'
```

Keep useful local lights sampled.

### Light on Concorde

As the photosphere disappears, soften into a `6500–7500 K` coronal rim grazing spine, bezels, fin and ogive, shading gently across upper surfaces. Wrap belly, nacelle sides and tail in low amber-violet horizon bounce. Use World `Is Diffuse Ray` and `Is Glossy Ray` independently of the saturated camera sky. Broader stronger diffuse fill and less glossy energy retain rich reflections.

Leave negative fill in door recesses, nozzle depths, cockpit corners and central underside. Check in grayscale for distinct Moon, crown, wing edge, rounded belly, paired engines and limb. Correct materials and light if the plane collapses to black. No camera-following white lamp.

## 10. Filmic surfaces and anti-CG inspection

### Two scales of edge

Apply scale or compensate for it. Size radii individually from intake lip to gauge rim and screw. Add segments for close reflections. Protect fine trailing edges, thin optical surfaces, masks, atmosphere and volumes.

```python
bevel = obj.modifiers.new("Machined edge", "BEVEL")
bevel.width = physical_edge_radius
bevel.segments = 2
bevel.limit_method = 'ANGLE'
bevel.angle_limit = 0.65
bevel.harden_normals = True
```

On suitable hero materials use `ShaderNodeBevel` with `samples = 2` plus subtle low-frequency ripple in the same basis. Feed Principled with

```text
Nfinal = normalize(Nbevel + controlled_surface_ripple)
```

Add fine bump or brushing only where resolved. Check moving highlights for excessive rounding.

### Patina and glass

Let years of testing break a long reflection on a well-kept aircraft. Stable local coordinates. Vary white dielectric paint by batch, panel sheen and fastener. Restrained coat, enough roughness to graduate the sky without clipping. Align axial and circumferential seams with stations. Press edges around dark recesses, pick out access covers and rivet rows. Slight installation ripple affects normals. Sparse grime darkens and roughens. Streak downstream of openings, bays and hot nacelles. Wear the matte mask lightly. No heavy rust or scratch blanket. Distinguish directional Alclad, titanium, heat-tinted steel, nacelle metal and fittings by reflectance and roughness.

Real Cycles reflection and transmission. Check windshield thickness, mounts, normals and double-layer internal reflection from both sides. Prefer clean thin optics to overlapping black arcs. Minute deterministic bow far below pane curvature breaks glints without waving straight lines. Chamfer quartz mounts. Optional `Coat Weight`, `Coat IOR` and distinct coat normal. Radial-machined cockpit rims, masked brushed roughness, concentric wear and dark enamel. Keep lit scales behind weakly reflective glass.

### Filter by projected size

Use `CameraData.View Distance` or equivalent.

```text
pixels ≈ w * focal_length_mm * image_width / (sensor_width_mm * d)
```

Near one pixel blend contrast toward spatial mean, transfer unresolved normal variance to roughness and fade recesses without color shift. Preserve phase, no abrupt detail swaps. Cover seams, rivets, windows, lettering, glass glints, screw circles, aggregate, joints, grooves, desert displacement, cables, dials, stars and cloud edges. Measure sparkle in motion full frame and cropped.

At shutter open, center and close use evaluated rays and nearest points to verify runway and gear, hinge clearance, bezel seats, rack feet, sockets, grips, intake/belly clearance and decal offset. Render uncertain contacts from diagnostic angles.

## 11. Flight, camera and shutter

### Stateless motion

`state = evaluate(global_frame_float)` returns take, clocks, aircraft pose and controls, Mach, engine, gear, cloud, shadow, Sun, phase, lighting, camera, lens and focus. Couple altitude, speed, displacement, pitch, bank, compression, nose, visor and nozzles. Preintegrate deterministically into curves, packed data or functions. No prior-frame physics, cumulative camera, particles or frame-order RNG. Derive independent streams from documented master `48123` and stable integer IDs, never randomized string hashes.

Contrast high takeoff attitude with shallow cruise. Let pitch and climb develop before stowage. Lead roll acceleration with control surfaces, follow with coordinated bank and subtle yaw/pitch. Fly a precise intercept. Reserve buffet for thrust and transonic wake. Suggest `127°C` with slight thermal expansion or highlight shift, never rubber flex.

### Splines

Independently control eye, target, roll, lens and focus. Use parameterized Catmull–Rom, Bézier or cubic Hermite with duration-scaled tangents.

```text
H(u) = (2u³ - 3u² + 1) P0
     + (u³ - 2u² + u) M0
     + (-2u³ + 3u²) P1
     + (u³ - u²) M1
```

Use arc length where needed. Match velocity through seamless joins and remove angular spikes. Integrate positive speed into the umbra, easing from lively tracking through `f1110` to low sustained drift, recovering through contact. Keep changing parallax. For mechanisms starting and ending at rest use

```python
def smootherstep(x):
    x = max(0.0, min(1.0, x))
    return x*x*x*(x*(x*6.0 - 15.0) + 10.0)
```

Avoid stopping at every control point.

### Horizon-level unwrapped XYZ Eulers

Blender camera looks down local `-Z`, up `+Y`. With world Z up and `delta = target - eye` use

```python
yaw = math.atan2(-delta.x, delta.y)
tilt = math.atan2(delta.z, math.hypot(delta.x, delta.y))
rotation = (math.pi / 2.0 + tilt, 0.0, yaw)
```

Unwrap yaw across the take via compatible Euler branches or continuous quaternion conversion. Check `to_track_quat` flips. Transport right or specify roll near vertical. Author underwing roll independently of aircraft bank unless attached. Inspect very small angles at 135 mm.

### Cut-teleport shutter guard

```python
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.5
```

Centered 180° at 24 fps exposes `1/48 s`.

```text
open   = f - 0.25
centre = f
close  = f + 0.25
```

```python
for frame in range(1, 2521):
    take = continuous_take_for(frame)
    samples = [
        evaluate_in_take(take, clamp(frame - 0.25, take.lo, take.hi)),
        evaluate_in_take(take, frame),
        evaluate_in_take(take, clamp(frame + 0.25, take.lo, take.hi)),
    ]
    bake_shutter_samples(frame, samples)
```

Key linearly at actual shutter positions with values clamped inside each take. Put any jump between close and next open, or switch guarded cameras. Match offsets to center with `Euler.make_compatible()`. Include aircraft children, props, lights and relocated geometry. At known discontinuities, if open–close travel exceeds e.g. `max(2 m, 0.02 × local_position_magnitude)` and center nearly matches one side, hold three samples at center for that jump. Protect legitimate fast travel. Bake deformations in order with stable topology and check analytical shader sampling.

Log hard cuts at `f168, f334, f500, f667, f888, f998, f1275, f1719, f2273`. Record any Shot 02 cut and real displacement under cloud, contacts `f1441→1442` and `f1996`, or quartz. Guard every jump. Keep `f1110` continuous and track through `f1830`. Inspect both sides and every take endpoint at native scale.

### Sightlines

Project landmarks and raycast between storyboard frames. Record normalized position, depth, apparent size and blockers. Check entire nose travel, wingtip clearance, four exhausts, dial glare, cabin path, measurable sunlit approach, limb/wing tangencies, unobstructed brightest filaments through most of Shot 09 and separation from the bright strip in retreat. Revise obstructed compositions.

## 12. Shared Cycles finish

One owner for World, exposure and compositor. Adapt to installed Blender 4.x properties and verify effective values.

```python
scene.render.engine = 'CYCLES'
scene.frame_start = 1
scene.frame_end = 2520

r = scene.render
r.resolution_x = 1920
r.resolution_y = 1080
r.resolution_percentage = 100
r.pixel_aspect_x = 1.0
r.pixel_aspect_y = 1.0
r.fps = 24
r.fps_base = 1.0
r.film_transparent = False
r.use_motion_blur = True
r.motion_blur_shutter = 0.5
r.use_compositing = True

r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
r.image_settings.color_depth = '8'
r.image_settings.compression = 15

view = scene.view_settings
view.view_transform = 'AgX'
view.look = 'AgX - Medium High Contrast'
view.exposure = 0.0
view.gamma = 1.0

cy = scene.cycles
cy.samples = 48
cy.seed = 48123
cy.use_animated_seed = False
cy.use_denoising = True
cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 8
cy.diffuse_bounces = 3
cy.glossy_bounces = 4
cy.transmission_bounces = 6
cy.transparent_max_bounces = 8
cy.volume_bounces = 2
```

Freeze `32–64` samples across workers. Benchmark 48, test 64 for volumes, glass, darkness and highlights. Validate adaptive minimum and noise threshold in motion if used. Enable scene and view-layer denoising. Prefer GPU OIDN (`denoising_use_gpu = True`), CPU denoise fallback for incompatibility. Use stable GPU compositing where supported, correct faulty operations or move compositing to a reliable path. Preserve accelerated Cycles. Fix noisy lighting at source without crushing contact peaks under global clamps.

### Device proof

Select a supported Cycles backend, enable compatible devices visible to the process, and set `scene.cycles.device = 'GPU'`. Use CPU rendering if no compatible GPU is available. Verify the settings in a fresh headless process.

### Optics

```text
Render Layers Image + Depth
        ↓
controlled depth of field
        ↓
high-threshold FOG_GLOW
        ↓
Composite
```

Prefer physical camera DOF focused on landmarks. For subtle Z-pass defocus use `use_zbuffer = True`, `use_preview = False`, f-stop `8–32`, `blur_max` around `0.45–3 px` at 1080p. Tune macro separately. Avoid stacking strong defocus or miniaturizing terrain. Keep controls, markings and corona sharp.

`CompositorNodeGlare` on high linear peaks only.

```python
glare.glare_type = 'FOG_GLOW'
glare.quality = 'HIGH'
```

| Input | Range |
|---|---:|
| `Threshold` | `3.2–4.5` |
| `Strength` | `0.035–0.075` |
| `Size` | `0.22–0.38` |

Inspect sockets on older builds. Translate threshold, mix and integer size for equivalent brightness. Check reheat, bead, prominence, quartz glint, gauge and strobe. No veil on sky or aircraft.

Let design and optics carry 1973. Optional fine seeded exposure-dependent grain, warm highlights, restrained blacks, slight edge softness and minute color separation. Check encoded type and gradients for crawl. No heavy vignette, fringing, dirt, fake scratches, damage, perforations or gate weave.

## 13. Original score and aerospace sound

Compose instrumental electronic pop and future bass offline in deterministic system Python/NumPy. Drop 1 carries force and acceleration. Drop 2 opens into breadth and melody. Keep 104 BPM through the spacious 52 BPM feel.

### Clock and harmony

Generate three full-length stereo float stems with headroom. Use `timing.py` for absolute boundaries. Master at 48 kHz with `360000/13` samples per beat.

```text
105 × 48,000 = 5,040,000 stereo sample frames
48,000 / 24 = 2,000 stereo sample frames per video frame
```

If synthesizing at `44,100 Hz`, preserve fractional timing and exact duration on conversion. Write deterministic `out/audio/master.wav`, correctly dithered 16-bit PCM or higher depth.

A4 = 440 Hz. F natural minor `F G Ab Bb C Db Eb`. Four bars **Fm9 → DbMaj7 → Ab → Eb** (`i – VI – III – VII`). Connect common tones while changing register, inversion, density, suspension and voicing.

| Chord | Sub-bass | Suggested pad and supersaw voicing |
|---|---|---|
| `Fm9` | `F1 = 43.65 Hz` | `F2 87.31`, `C3 130.81`, `F3 174.61`, `G3 196.00`, `Ab3 207.65`, `Eb4 311.13` |
| `DbMaj7` | `Db2 = 69.30 Hz` | `Db2 69.30`, `Ab2 103.83`, `F3 174.61`, `Ab3 207.65`, `C4 261.63`, `F4 349.23` |
| `Ab` | `Ab1 = 51.91 Hz` | `Ab1 51.91`, `Eb2 77.78`, `Ab2 103.83`, `C3 130.81`, `Eb3 155.56`, `Ab3 207.65`, `C4 261.63` |
| `Eb` or `Ebadd9` | `Eb2 = 77.78 Hz` | `Eb2 77.78`, `Bb2 116.54`, `Eb3 155.56`, `G3 196.00`, `Bb3 233.08`, `F4 349.23` |

**Drop 2 call and answer**

```text
Ab4 – G4 – F4 – Eb4 – F4
C5  – Bb4 – Ab4 – G4
```

| Pitch | Frequency |
|---|---:|
| `Eb4` | `311.13 Hz` |
| `F4` | `349.23 Hz` |
| `G4` | `392.00 Hz` |
| `Ab4` | `415.30 Hz` |
| `Bb4` | `466.16 Hz` |
| `C5` | `523.25 Hz` |
| `F5` | `698.46 Hz` |
| `G5` | `783.99 Hz` |
| `Ab5` | `830.61 Hz` |
| `C6` | `1046.50 Hz` |

Wide saw-bell hybrid. After attack introduce `5.5 Hz` vibrato, `±0.4%` pitch. Dotted-eighth ping-pong delay `0.75 × BEAT_S ≈ 0.432692 s`. Hold the call as the wing clears the crown. Lift the answer an octave or widen it on the quartz passage.

### Stem 1 · Score

- **Kick.** Exponential sine sweep `145 Hz → 44 Hz` over `55 ms`, integrated phase, bandpassed onset click, `180 ms` tail. Layer short sync impacts separately.
- **Snare/clap.** Decaying `190 Hz` body plus independent filtered noise bursts at `0`, `11`, `22 ms`, concentrated `1.2–6.5 kHz`. Short plate or Schroeder width. Driving backbeat on 2 and 4.
- **Hats.** Short filtered noise and inharmonic partials. Pattern decay, brightness, velocity and accent through closed eighths, selected sixteenths and fills.
- **Supersaws.** Seven voices per note at `[-18, -11, -5, 0, +5, +11, +18]` cents, balanced stereo. Band-limit via Nyquist-aware additive or polyBLEP. Open resonant filter smoothly with altitude.
- **Bass.** Center lightly saturated `43–78 Hz` sine. Detuned saw Reese `100–600 Hz`, `±12 cents`, cut below `90 Hz`. Duck pads, saws and selected bass from kick events `6–9 dB` in drops, smooth `140 ms` recovery and continuous transitions.
- **Plucks.** Triangle/saw, exponential `85 ms` decay. Sixteenth chord arps Bars 7–12 and parts of 24–36. Follow climb in octave and contour, save clear highs for approach.
- **Strings, pads, choir.** Slowly detuned layers, gentle stereo and filter motion, synthetic breath formants. Sustain common tones across breakdown.
- **Bells.** Sparse stretched or inharmonic F5, Ab5, C6 groups at interception, beads and exit. High partials die first.
- **Piano.** Soft decaying harmonics, weak hammer noise and initial brightness shift. Bring motif down into intimate register, sustain to master fade.

Seed noise. Maintain appropriate phase continuity, clickless envelopes, smooth filters and uninterrupted reverb tails.

### Stem 2 · Frame-locked aerospace foley

- Four Olympus harmonic spools `800–2800 Hz` with low resonance. Raise pitch and density Bars 1–6, distinct stable rotor phases and spectra.
- Metal ring plus filtered clicks `f194`, `f222`. Low throttle slide, quieter low accents for visor seat and door closure.
- `f334` broadband ignition, pink/brown `80–450 Hz` body, crackle, rising turbine, `15–35 Hz` combustion modulation. Follow engine state through takeoff shutdown, Mach `0.95–1.7` return and complete cutoff near `f709`.
- `f667` cinematic double N-wave impulse below `120 Hz`, shear transient and `80→35 Hz` falling tail. Sync to crossing without implying ground arrival time.
- From cruise to end, continuous stereo wind and airframe resonance `180–650 Hz` plus fine hiss. During `f1719–1829` set tiny shutter, relay or clock ticks apart from beat. Lose high reflections through roof.

Increase airflow with acceleration. Soften highs in cloud and with distance. Narrow onboard sound to structural conduction, open chase air, avoid strong Doppler when tracking.

### Stem 3 · Shadow and light

- `44.0–47.5 s` deep `110→43.65 Hz` swell weighted at `f1110`, centered lows beneath filtered upper harmonic and widening reverb.
- `58.0–60.2 s` ascending F4, C5, F5, G5, Ab5, C6 crystal cluster. Brighten and widen to strongest arrival exactly `60.000000 s`.
- Sustain faint, slowly evolving overtones through anthem and cabin. Let stillness survive Drop 2.
- `83.0–86.0 s` return at `f1996` with Ab, C, Eb, G over Db or Eb. Bloom highs, release low tension. Dissolve into Fm9 without another impact.

### Arrangement

| Bars | Musical movement |
|---|---|
| 1–3 | Filtered dark Fm9-centered atmosphere, pad cutoff approximately `450→900 Hz`, soft downbeat heartbeat, engine spool |
| 4–6 | Closed eighth-note hats, muted root pulse and pluck, mechanical preparation growing into the groove |
| 7–9 | Sixteenth arp, snare and rim on 2 and 4, opening pad filter `900→2800 Hz`, ignition impact and octave lift |
| 10–12 | Quarter-, eighth-, then sixteenth-note snare build, pitch rise and filtered noise sweep approximately `500→10000 Hz` |
| Last beat before Bar 13 | Brief withdrawal of musical mass during approximately `27.115–27.692 s`, with a tiny tension cue and a short physical tail |
| 13–16 | Drop 1, full sidechain groove, sub, Reese, wide chords and impact at the condensation event |
| 17–18 | Sustain the driving arrangement while the Machmeter settles |
| 19–20 | Reduce filter cutoff from approximately `12 kHz→700 Hz`, increase planetary tension |
| 21–23 | Slow Motion breakdown, full drums removed, half-time pulse, spacious F-minor shimmer, sub pulses and bells |
| 24–26 | Ascending synthesized choir and strings, tension through DbMaj7, Eb, Fm and a C7sus4-like suspension, accelerating subdued heartbeat |
| 27–31 | Drop 2, maximum breadth, soaring stated melody, heroic octave layers, full drums and a fill into Bar 31 |
| 32–36 | Climax continuation, syncopated variations, crystalline arpeggios, laboratory sounds, final melodic lift |
| 37–38 | Half-time decompression, bright contact shimmer and warm sustained harmony |
| 39–41 | Remove full percussion, allow reverberant DbMaj7 → Eb → Fm9 motion to expand |
| 42–45.5 elapsed bars | Tender returning motif and lingering Fm9 pad, smooth release only in the last `0.800 s` |

### Master

Protect lead, mechanical details and contact overtones from turbine masking with spectral allocation and automation. Check summed mono, saturate gently, control dynamics and limit with AAC headroom. Preserve contrast.

| Measure | Required or intended value |
|---|---|
| Integrated loudness | Target `-16.0 LUFS`, within approximately `±1 LU` |
| True peak | `≤ -1.0 dBTP`, including the decoded AAC result |
| Full-program RMS | Greater than `-48 dBFS` |
| Every aligned five-second window | All 21 windows greater than `-54 dBFS`, target comfortably above `-38 dBFS` |
| Every equal ninth of the program | All nine windows greater than `-54 dBFS`, target comfortably above `-38 dBFS` |
| Clipped sample percentage | Less than `1%`, target `0%` |
| Channels | Two meaningful stereo channels |
| Samples | Finite, no NaN or infinity, correct final duration |

Document full scale. Measure combined and individual channels. At 48 kHz use `240,000` sample frames per aligned window, `560,000` per ninth. Keep the pre-drop breath alive with pressure texture. Aim for breakdown RMS `-24 to -18 dBFS`, last five seconds above `-35 dBFS`.

Fade everything including tails only from sample `5,001,600` at 48 kHz. Unity beforehand. Normalize `x ∈ [0,1]` over `104.200–105.000 s` with smooth entry and zero endpoint.

```text
gain(x) = (exp(-k*x) - exp(-k)) / (1 - exp(-k))
```

Measure WAV and decoded AAC. Adjust master for overshoot, encode and check again.

```bash
ffmpeg -hide_banner -nostats -i out/audio/master.wav \
  -af "ebur128=peak=true" -f null -
```

Inspect full waveform and spectrogram (`showwavespic`, `showspectrumpic` or NumPy) against ledger. Enlarge both drops and contacts. Verify exact fade onset.

## 14. Production architecture

Before scene modules, lock units, axes, origin, clocks, cuts, landmarks, color, atmosphere, render policy, seeds, interfaces, tiers, naming, audits, shards and recovery in `CONVENTIONS.md`. Keep `DESIGN.md` current with visual direction, hardware, exclusions, shot ledger and inspection windows. One codebase and clock across tiers.

Separate production, aircraft, world, shots, audio, review and assembly. Share scene, materials, state and landmarks by context. Build named assets once via direct data APIs. Batch static geometry and instance safe repeats. Leave moving components independent. Register pure functions such as

```python
def local_pose(frame):
    return position_xyz, rotation_xyz, scale_xyz
```

```python
def optical_state(frame):
    return {
        "sun_direction": ...,
        "photosphere_fraction": ...,
        "corona_strength": ...,
        "horizon_radiance": ...,
        "airlight": ...,
        "visibility": ...,
    }
```

Bake required key and shutter samples. Resolve imports from project root, dependencies relative, independent of UI, prior session and user preferences.

## 15. Five-stage gated production workflow

| Tier | Resolution | Suggested samples | Purpose |
|---|---|---:|---|
| `board` | `960×540` | `3` | Fast blockout animatic and editorial movement |
| `still` | `1280×720` | `16` | Start/middle/end composition and action checks |
| `preview` | `960×540` | `6` | Refined moving sequence with final asset definitions |
| `look` | `1280×720` | `40` | Material, atmosphere and optical development |
| `final` | `1920×1080` | `32–64` | Final-spec benchmarks, crops and production |

Vary sampling, tessellation and secondary detail only. Preserve cameras, identity, action, timing and exposure.

### Stage 0 · Prove the pipeline

Check headless Blender 4.x, Python, NumPy, encoders, filters, probe and devices. Test coated warm white, metal and quartz spheres with an emissive glint. Verify AgX, GPU denoise, compositor and full-color PNG pixels. Run ≈60 frames through motion, hard cut, bright glint and darkness. Inspect shutter both sides. Reopen at arbitrary frame. Test stereo encode, container and loudness. Fix invalid output before proceeding.

### Stage 1 · Layout

Block the complete aircraft and mechanisms, interiors, ports, runway, clouds, Earth, shadow, eclipse and cameras. Render start/middle/end and subevents for every shot. Play full `board` animatic with preliminary pulse, harmony and impacts from score code, then muted. Check opening pull, ogive, phase changes, cut direction, mechanism readability, slowdown, shared crown frame, totality visibility, exact 60 s lock and sustained ending. Fix obstruction and staging now.

### Stage 2 · Refine

Preserve at least two serious rounds in separate directories. Compare identical frames side by side, `look` sheets of starts, middles, ends, cut neighbors and processes plus 1:1 `final` crops. Annotate review copies only. Inspect all §5 actions, particularly hinge overlap and slots, tip droop and six elevons, splitters and eyelids, tire contact and bays, every marking, port fasteners and optical alignment, dials and controls, brushed racks and cables, cloud coverage, horizon terrain, shadow shape, each contact and corona layer, dual rim and bounce, last lit view. Judge scale, depth, silhouette, contact, surface and color.

Render continuous final-asset excerpts through rotation, wipe, nose lock, cone, shadow entry, diamond, window and recovery. Use ≈2-second native clips for flicker and shutter. Screen full refined `preview` with finished arrangement and transitions at speed and run temporal tests.

### Stage 3 · Independent blind pixel-only anti-CG review

First show an independent reviewer unlabeled imagery and clips without source, explanations or expected answers. If unavailable, isolate a separate blind pass without implementation access and report the method honestly. Ask for identity, event order and evidence, first synthetic impression, floating contacts, repeated texture, plastic or black holes, wing recognition, reheat cutoff, approaching shadow, eclipse structure, aircraft depth, mechanical camera moves, hidden glitches and emotional completion. Judge wheel slip, crawl, motion, shadow speed and shutter from neighbors or clips.

Log stable issue ID, frames, observation, certainty, severity, remedy, corrected evidence and status. Fix serious defects and repeat review.

Benchmark **64 final-quality frames** across the film. Recommended set follows.

```text
1, 80, 167, 168, 194, 222, 250, 333,
334, 415, 444, 499, 500, 550, 556, 562,
580, 651, 666, 667, 675, 709, 775, 887,
888, 990, 997, 998, 1060, 1109, 1110, 1150,
1190, 1274, 1275, 1330, 1360, 1390, 1429, 1440,
1441, 1442, 1500, 1580, 1663, 1718, 1719, 1776,
1829, 1830, 1850, 1940, 1995, 1996, 2030, 2080,
2106, 2130, 2272, 2273, 2390, 2500, 2501, 2520
```

Record startup/build, median and upper-tail frame time, peak memory, observable VRAM/utilization, denoise, compositor and integrity. Estimate cost by shot. Reopen and repeat shuffled frames. Compare state, pixels, camera, light, gear, phase and blur beyond hardware variance. Test sustained memory. After corrections freeze SHA-256 manifest of modules, clock, configuration, generated inputs and build identity with effective settings and version. Update on changes and rerender all affected frames.

### Stage 4 · Release

Build, shard, synthesize all stems, audit every unfaded frame and inspect reports. Pass preflight before fade, encode and full decode. Plain `bash render.sh` runs production unattended, independent of development reviews, outside approval or UI.

## 16. Blender rendering

### Method 1 · Preferred baked scene

```bash
"${BLENDER:-blender}" --background --python-exit-code 1 --python build_scene.py
```

Verify save of root `scene.blend`. Pack every asset. Bake full delivery settings, PNG auto-extension, cameras and switches, shutter guards, flight and actuators, clouds, umbra and sky, Empty transforms, shaders, lights, optics, fixed seed and denoise. Native keys, constraints, shape keys and deterministic nodes. Drivers must be headless-safe without Python namespace. No `frame_change_pre`, `frame_change_post`, simulation warmup, cache rebuild or live update loop.

Reopen independently. Test `334, 667, 1110, 1441, 1442, 1829, 1996, 2520` directly for camera, shutter, atmosphere, eclipse, devices and naming.

```bash
"${BLENDER:-blender}" --background scene.blend -s 1 -e 2520 -o //out/frames/frame_#### -a
```

Blend-relative sequence `out/frames/frame_0001.png`, `frame_0002.png` through `frame_2520.png`. No serial full-production loop.

### Method 2 · Shard-aware Python

For a custom parallel render, set the frame assignment for each worker.

```python
import os

SHARD_INDEX = int(os.environ.get("FRAME_WORKER_INDEX", "0"))
SHARD_COUNT = int(os.environ.get("FRAME_WORKER_COUNT", "1"))

if SHARD_COUNT < 1 or not 0 <= SHARD_INDEX < SHARD_COUNT:
    raise ValueError("Invalid Blender shard assignment")

owned_frames = [
    f for f in range(1, 2521)
    if (f - 1) % SHARD_COUNT == SHARD_INDEX
]
```

Default 0/1 for local use. For parallel rendering, verify disjoint complete coverage. No nested workers. Each uses visible devices, frozen inputs, absolute full-timeline take and subframes. Render only owned frames to unique temporary names. Check operation and actual image, publish by `os.replace()`. Preserve peers’ output. Log frame, shot, seed and render settings where useful. Propagate errors. Parent alone handles audio, audit and encode.

### Memory and preview

Profile long runs. Allow `use_persistent_data = True` only if stable. For growth set `scene.render.use_persistent_data = False` and retest. Rotate scripted processes if necessary, initially ≈20 frames per process. Resume directly with validated records from the same freeze. Preserve denoise, clouds, resolution and shutter.

Support sparse single-GPU preview, preferably `PREVIEW=1 bash render.sh`, plus continuous transition ranges. Use separate tier outputs.

```bash
"${BLENDER:-blender}" --background scene.blend \
  -o //out/preview/frame_#### \
  -f 80,250,415,580,775,990,1190,1360,1580,1850,2130,2390
```

### Executable root entrypoint

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

BLENDER_BIN="${BLENDER:-blender}"
PY_BIN="${PY:-python3}"

mkdir -p out/frames out/audio out/audit
```

Complete the pipeline. Clean only owned outputs. Exclude stale and preview images. Explicit resume requires matching manifest and validation of each reused frame. Check all subprocesses. Log stage/frame and exit nonzero on unrecovered failure. Atomically rename the verified MP4 to `out/final.mp4`.

## 17. Automated preflight

### Every unfaded source

Python must decode all 2,520 originals including totality and the final 20. **GPU compositor black-frame guard** applies even after successful Cycles exit. On display-referred RGB8 use Rec.709.

```python
rgb = decoded_rgb.astype(np.float32)
luma = (
    0.2126 * rgb[..., 0]
    + 0.7152 * rgb[..., 1]
    + 0.0722 * rgb[..., 2]
)
mean_luma = float(luma.mean())
```

Hard fail `mean_luma < 2.5` or `mean_luma > 253.0`, peak ≤3, overwhelming near-black without structure or equivalent white failure. Keep mist and flashes photographic. Log mean, deviation, percentiles, extremes and near-black/white fractions.

Numerically sort exact indices 1–2520. Reject extra, duplicate, missing, partial, stale and mixed-tier files. Check PNG signature, IHDR, RGB8 1920×1080, lengths, CRCs, complete data, end marker, trailing bytes, release and available settings. Without Pillow use standard library plus streaming ffmpeg. Require globally unique decoded RGB SHA-256, reporting both indices for every match.

```python
digest = hashlib.sha256(
    np.ascontiguousarray(rgb8).tobytes()
).hexdigest()
```

### Cut-aware temporal screening

Area-filter Rec.709 luma to `256×144` floating 8-bit units. Within continuous takes calculate

```text
md[f]   = mean(abs(Y[f] - Y[f-1]))
md4[f]  = mean(abs(Y[f] - Y[f-4]))
md16[f] = mean(abs(Y[f] - Y[f-16]))

pulse[f] = mean(abs(Y[f] - 2*Y[f-1] + Y[f-2]))
```

Record `peak_tile`, maximum mean absolute change and coordinates across `16×9` tiles of `16×16` pixels. Catch clipped geometry, reflection blocks and volume bounds. Estimate robust median displacement across textured patches by gradient least squares or coarse-to-fine matching. Reject ill-conditioned sky patches. Report e.g. 960-wide equivalent pixels.

```text
velocity[f] = (vx[f], vy[f])
jerk[f] = length(velocity[f] - velocity[f-1])
```

Compare metrics within ±12 frames by median and median absolute deviation with fixed floors. Flag spikes, reversals, pulses, tile anomalies, luma or dark-fraction jumps, repeated thumbnails, size/position jumps, large `md16` with little two-frame movement, relative corona jumps and disappearing details. Four consecutive `md < 0.035` require review. Correct effective freezes.

Skip comparisons spanning any real hard cut including longer lags. Report cut differences separately. Inspect streaks, pose, light, props and direction. Keep `f1110` continuous. Review full cloud and flash envelopes including recovery. Intended pulses never excuse blank frames or bad tiles. Show flags on sheets with 1–2 neighbors per side, frame, event, value and tile location. Resolve significant flags in ledger.

### Nine segments plus twelve shots

`105/9 = 11.666666… s`, 280 frames each.

| Segment | Frames | Center and approximately 1.25 s later | Expected visual substance |
|---:|---|---|---|
| 1 | `1–280` | `141`, `171` | Las Palmas aircraft and analog cockpit |
| 2 | `281–560` | `421`, `451` | Four-engine acceleration, runway departure and climbing gear |
| 3 | `561–840` | `701`, `731` | Needle profile, transonic wake and dry high-altitude flight |
| 4 | `841–1120` | `981`, `1011` | Machmeter and dramatic approaching umbra |
| 5 | `1121–1400` | `1261`, `1291` | Violet eclipse dusk, quartz ports, second-contact preparation |
| 6 | `1401–1680` | `1541`, `1571` | Silver corona and low-angle Concorde hero movement |
| 7 | `1681–1960` | `1821`, `1851` | Scientific aperture transit and the shadow race |
| 8 | `1961–2240` | `2101`, `2131` | Third Contact and restored golden illumination |
| 9 | `2241–2520` | `2381`, `2411` | Long-lens flight and receding Earth |

Check pairs, distributed samples, segment motion and every shot’s center and boundaries. Aim for sampled luma mean >5, standard deviation >8, separated MAE >1.0 and large-scale luma/RGB changes >8.0 between distinct early, middle and late settings. Check adjacent diversity. No empty holds or fabricated motion from noise, jitter, dithering or pixel edits.

Restart faulty processes, rerender failed global frames from freeze and recheck neighbors. Repair systemic causes across affected ranges. Never substitute stills, neighbors or interpolation. Record decoded and unique counts, brightness range, missing indices, failures, flags, exceptions, window results and verdict in indexed reports such as

```text
out/audit/source_summary.json
out/audit/frames.csv
out/audit/temporal.csv
out/audit/events.csv
out/audit/segments.json
out/audit/cuts.json
out/audit/audio.json
out/audit/encode.json
out/audit/decode.json
```

## 18. Assembly and full decode

### Closing fade only at 104.200–105.000 s

Keep original PNGs intact. After preflight link or stream unchanged images and generate adjusted `f2501–2520` in validated RGB assembly. Frame 2501 begins at `104.166666… s` and spans onset. Sample a smooth fade at `t_end = f / 24` with clamped `(t_end - 104.2) / 0.8` or integrate display intervals. Full gain earlier, black by end of 2520, simultaneous audio release. Use correct linear conversion or verify smooth display fade before limited YUV. Match reference thumbnails exactly. No padding or repeated tail.

### Encode from zero PTS

```bash
ffmpeg -nostdin -y -hide_banner -loglevel error -xerror \
  -framerate 24 -start_number 1 -start_number_range 1 \
  -i out/assembly/frame_%04d.png \
  -i out/audio/master.wav \
  -map 0:v:0 -map 1:a:0 \
  -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709" \
  -c:v libx264 -preset slow -crf 15 \
  -pix_fmt yuv420p \
  -fps_mode passthrough \
  -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 \
  -video_track_timescale 24000 \
  -c:a aac -b:a 256k -ar 48000 -ac 2 \
  -t 105.000 \
  -movflags +faststart \
  out/.final.pending.mp4
```

Allow equivalent CRF `13–16`, stereo AAC `192–256 kbit/s` or better. Preserve gradients and fine structure. For RGB pipes specify format, dimensions, count and identical range conversion. Reject `frame_2521.png`, gaps, inferred rates, padding, `-shortest` truncation or frame conversion repairs. Inputs already span exactly 105 seconds.

### Probe and decode

```bash
ffprobe -v error -count_frames \
  -show_streams -show_format \
  -of json out/.final.pending.mp4
```

Parse rational rates and time bases. Assert exactly one video and one audio stream matching §1, nominal and average 24/1, 2520 decoded frames, zero start, 105.000 s video and container, TV range, BT.709 primaries/transfer/matrix, intended AAC rate and aligned boundaries.

```bash
ffmpeg -nostdin -hide_banner -loglevel info -nostats \
  -xerror -err_detect explode \
  -i out/.final.pending.mp4 \
  -map 0:v:0 -an \
  -vf "showinfo,extractplanes=y,scale=96:54:flags=area:in_range=full:out_range=full,format=gray" \
  -fps_mode passthrough \
  -f rawvideo -
```

Drain raw output and stderr concurrently or via temporary files. Parse `showinfo` for every intact frame `n = 0..2519`, PTS `n/24`, duration `1/24 s` where available, geometry, format, color and plane checksum combinations. Reject unintended duplicates, black or overexposed frames. Within fade compare exact envelope and fix premature collapse to repeated black.

Compare each `96×54` area thumbnail with corresponding assembled RGB Rec.709 luma including fade. Expand limited Y exactly once.

```text
Yfull = clamp((Ylimited - 16) * 255 / 219, 0, 255)
```

```text
MAE = mean(abs(decoded_full_range_luma - reference_full_range_luma))
```

Require **MAE ≤ 3.0** per frame. Record worst error and index. Investigate slips, range, color, fade or damage.

### Decoded AAC

```bash
ffmpeg -nostdin -v error -xerror \
  -i out/.final.pending.mp4 \
  -map 0:a:0 -vn -ac 2 -ar 48000 \
  -f f32le -
```

Use timestamps and priming/padding metadata to isolate the true presentation interval without hiding drift. Repeat all §13 measurements including `ebur128=peak=true`, 21 windows and nine segments on finite stereo. Check channel energy, coherence, first and last sound and exact release. Compare waveforms or correlate envelopes at `f334, f667, f1110, f1441, f1996`. Bar 27 stays centered at 60 seconds. Play through with sound when possible. Check soft lab cues and release into sunlight.

## 19. Scope

Open directly on flight preparation. No fade-in, historical prologue, boarding, airport tour, extended landing or unrelated spaceflight. Only diegetic markings. No HUD, counters, maps, reticles, captions, titles, credits, overlays, debug UI, watermarks, narration, vocals or lyrics. No slideshow, background movie, static pans, repeated spins, random zoom, focus hunting, speed lines or binary light swaps.

## 20. Final acceptance

Deliver complete local sources, executable `render.sh`, documentation, review and validation tools and verified `out/final.mp4`. In `README.md` explain commands, modules, GPU behavior, assumptions and reports. Document station refinements, celestial scale and time compression. Separate measurements from intentions. Require all gates and judge the result in motion for rhythm, material truth, optical restraint and emotional continuity.

### The final image to remember

A thin, white, impossibly fast machine has entered the shadow of the Moon.

Above its silver leading edge, the Sun's atmosphere opens into delicate streams of light. Far below, the desert is almost invisible. Beyond the shadow, the Earth burns quietly around its entire circumference. Inside the narrow cabin, an instrument continues to count.

For a few seconds the audience should forget the engine power, the speed and the extraordinary precision that made the image possible.

They should simply feel how much longer the light has been allowed to stay.
