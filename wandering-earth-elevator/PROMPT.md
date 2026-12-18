# `wandering-earth-elevator` — From the Equator to Orbit

## Original Verbatim Prompt

> 使用Blender，以照片级真实的质量复刻《流浪地球2》中的太空电梯，制作一段60秒的4K电影级连续镜头，从地面基地出发，跟随太空电梯高速上升，穿过云层与大气层，最终抵达太空并俯瞰整个地球。深入研究电影设定和真实航天工程资料，充分利用子Agent持续优化机械结构、环境细节、尺度感、光影和摄影机运动，直到达到尽可能接近顶级科幻电影的视觉水准。

## Execution Contract

Deliver the film at **45.0 seconds, 1920×1080 (1080p), 24 fps, exactly 1,080 frames**, with synchronized stereo AAC audio and entirely self-contained offline execution. These requirements supersede the original duration and resolution. Preserve the original photorealistic ambition, monumental engineering scale, and especially **连续镜头 — one continuous, unbroken ascent from the terrestrial launch complex to an orbital panorama**.

Build the complete film in an initially empty workspace. Deliver an executable `render.sh` at the repository root. Running:

```bash
bash render.sh
```

must deterministically produce **`out/final.mp4`** from the supplied source code, without manual preparation or intervention.

| Property | Required delivery |
|---|---|
| Renderer | Blender 4.x, Cycles GPU |
| Picture | 1920×1080, square pixels, progressive, full 16:9 image |
| Frame rate | Exactly 24 fps |
| Duration | Exactly 45.0 seconds |
| Frame range | `frame_start = 1`, `frame_end = 1080`, inclusive |
| Video | H.264, `yuv420p`, limited-range BT.709, high-quality encode |
| Audio | Synchronized stereo AAC, 48 kHz preferred, 44.1 kHz accepted |
| Camera | One continuous spatial and temporal trajectory |
| Ending | Fade to black and silence only during 44.4–45.0 seconds |
| Entrypoint | `bash render.sh` |
| Final artifact | `out/final.mp4` |

Use the preinstalled environment:

- `"${BLENDER:-blender}"` for Blender and Cycles.
- `"${PY:-python3}"` for production orchestration, synthesis, processing and verification. NumPy is guaranteed. Pillow and SciPy are optional.
- `ffmpeg` and `ffprobe` on `PATH`.

**Everything must work offline.** No external downloads, network requests, package installation, `pip install`, vendored libraries, downloaded `.blend` files, HDRIs, textures, geometry, footage, music or sound effects. No generative-AI imagery, video, audio or asset generation. Construct the scene, materials, planetary surface, atmospheric effects, animation and soundtrack procedurally using the available tools.

Use your existing knowledge of the film's industrial science-fiction setting and real aerospace engineering to inform the work. Develop original geometry, cinematography, surface treatments and sound design for this ascent. All design research and execution must remain compatible with the offline environment.

## Production Philosophy

**This is a quality-first, unconstrained-tokens production brief.**

Spend the tokens, implementation effort and iteration necessary to achieve theatrical visual fidelity. Code brevity, minimal line count and the smallest possible implementation are secondary to the finished picture.

Treat this as a miniature visual-effects production with a shared technical constitution, coherent art direction, independently inspectable departments, measured render performance, repeated visual review and rigorous release checks.

Use specialized sub-agents wherever available to develop and refine mechanical engineering, coastal environments, atmospheric rendering, orbital structures, planetary appearance, camera motion, sound and independent visual review. Give each department a defined interface and ownership boundary. Integrate frequently through one authoritative scene builder and renderer. If delegation is unavailable, perform the same passes systematically yourself.

The audience should understand the entire journey with the soundtrack muted. Then the soundtrack should make the mass, acceleration, atmospheric transition and final revelation felt physically.

The defining visual question is **what happens to the apparent size of a machine when the landscape beneath it becomes a planet?**

---

## 1. Creative Direction

### The machine

The protagonist is a colossal tether-guided orbital climber, carriage **07**.

Give it a recognizable industrial silhouette that survives changes in photographic scale. Its primary structure surrounds a bundle of tensioned elevator strands. Four substantial propulsion assemblies extend around the lower chassis. The long central pressure vessel, structural shoulders, service collars, observation gallery and articulated guide bogies should read as parts of one engineered vehicle.

Establish three persistent identifying features:

- A broad, weathered ivory pressure hull interrupted by dark graphite structural ribs.
- A pair of asymmetric safety-orange longitudinal bands and a large, physically painted **07** identification marking.
- Four recognizable copper-darkened engine bells, arranged around the central tether clearance.

Keep these identifiers consistent throughout the ascent. The carriage should remain recognizable in silhouette, reflected light, bright cloud vapor and distant orbital views.

Build the machine at a believable architectural scale. A useful starting point is a 55–75 m tall carriage with a 16–24 m wide main body, surrounded by a larger propulsion and guidance envelope. Establish its size through observation windows, access hatches, stair flights, handrails, service vehicles, cable trays, maintenance decks and fastening patterns.

### The world

Set the launch complex on an equatorial coastline in humid marine daylight. Establish the relationship between the ocean, mountainous or forested shoreline, port infrastructure, enormous launch foundations and the nearly vertical tether disappearing into the bright sky.

The launch site should feel occupied, maintained and exposed to decades of salt, rain, exhaust and heavy machinery.

The orbital terminus is a rotating ring-and-truss station with a stationary tether spine, rotating habitation or industrial sectors, radial transfer structures, illuminated docking recesses, radiator banks and comparatively delicate solar hardware.

The station should inherit the engineering vocabulary established at the launch complex. Repeat recognizable structural profiles, safety-orange machinery, segmented pressure vessels, inspection lighting and attachment hardware across both locations.

### The color journey

Progress continuously through five families of light:

1. Warm directional sunlight, humid blue shadows, oxidized steel and pale coastal concrete.
2. White-hot engine cores, luminous exhaust, amber warning beacons and backlit steam.
3. Turquoise ocean, sunlit cloud towers, desaturated blue-gray cloud interiors and brilliant silver vapor.
4. Deep cobalt upper atmosphere, increasingly hard solar illumination and a thinning atmospheric horizon.
5. Rich orbital black, cold reflected Earthlight, warm station windows, restrained metallic glints and a luminous turquoise planetary limb.

The change in palette must emerge from changing atmospheric density, viewing direction, illumination and material response under a shared exposure.

---

## 2. Lock the Shared Production Constitution

Before constructing production assets, write `CONVENTIONS.md` and implement a single authoritative timing and coordinate module. Every department must use it.

A suitable modular arrangement is:

```text
CONVENTIONS.md
DESIGN.md
render.sh
build_scene.py
src/
    timing.py
    geometry.py
    materials.py
    world.py
    atmosphere.py
    launch_complex.py
    tether.py
    carriage.py
    propulsion.py
    clouds.py
    station.py
    earth.py
    camera.py
    optics.py
    audio.py
    audit.py
    encode.py
out/
    frames/
    audio/
    qa/
    final.mp4
```

Adapt the organization to the production as needed. Maintain one codebase across every quality tier.

### Coordinates and clock

Lock the following conventions:

- One Blender unit equals one meter for local engineering geometry.
- `+X` points east, `+Y` points north, and `+Z` points vertically outward from the equatorial launch site.
- The launch-site datum is sea level, `z = 0`.
- The tether axis, carriage guide center, orbital transfer hub and planetary center share one radial reference.
- Use a fixed production seed, for example `48123`, with deterministic derived seeds for individual assets and procedural fields.
- The global frame clock is:

```python
FPS = 24
FRAME_START = 1
FRAME_END = 1080
DURATION = 45.0

t = (f - 1) / 24.0
u = t / 45.0
```

Apply the same formula to fractional shutter samples. Frame 1 begins at `t = 0`, and frame 1080 begins at `t = 44.958333…`. The final display interval ends at exactly `45.0s`.

Provide shared functions for at least:

```text
altitude(t)
climb_velocity(t)
camera_pose(t)
solar_direction(t)
atmosphere(t)
engine_throttle(t)
clamp_release(t)
gantry_extension(t)
station_rotation(t)
rcs_events(t)
audio_cues(t)
```

Use shape-preserving cubic interpolation, analytic easing and physically motivated phase curves. Match position and velocity through all milestone boundaries. Avoid automatic Bézier overshoot in altitude, mechanical travel, lens values and emission power.

### Stateless frame evaluation

**Any frame must evaluate correctly in isolation, in reverse order, repeatedly, or on a different GPU worker.**

- Build each object's geometry once.
- Derive every animated state from absolute frame time.
- Bake motion curves, shader parameters, transforms, shape keys and any necessary simulation results before final rendering.
- Use deterministic procedural coordinates for evolving vapor, waves, weathering, exhaust turbulence and cloud structure.
- Derive mechanical phase from traveled distance where appropriate. A guide roller's rotation follows carriage travel and wheel radius.
- Never accumulate motion from the preceding frame.
- Never depend on a sequential physics simulation, mutable random stream, previous-frame image, viewport state or a continuous Blender session.
- Never rebuild the entire scene on every frame.

For the preferred baked `.blend` workflow, all these states must survive saving, closing and reopening Blender without runtime Python frame handlers.

### Traveling over planetary distances

A 45-second ground-to-orbit ascent requires cinematic time compression. Design a continuously accelerating and decelerating spatial trajectory. Preserve inertia, consistent perspective, believable local motion and proper scale relationships throughout the compression.

A useful starting altitude schedule is:

| Time | Approximate physical regime |
|---|---|
| 0–10s | Berth and launch platform |
| 12s | Liftoff |
| 15s | 0.3–0.6 km |
| 20s | 4–5 km |
| 25s | 13–16 km |
| 30s | 80–120 km |
| 30–35s | Strongly time-compressed transit into orbital altitude |
| 35–40s | Closing the remaining kilometers to the station |
| 40–45s | Carriage arrival and camera retreat above the orbital complex |

Use an Earth radius of approximately `6,371 km`. A geostationary-class terminus around `35,786 km` above the equator gives a convincing full-disk view at the finale.

Design the long transit using smooth interpolation in a logarithmic distance or remaining-distance parameter where useful. The visible rate of change of the Earth, sky and vehicle should remain controlled even when the represented physical distance changes rapidly.

Protect Blender's floating-point precision. Keep the carriage and hero camera geometry in a shared local coordinate frame. Evaluate distant-object positions from double-precision physical coordinates before converting them to Blender transforms. A continuously moving local origin or a mathematically equivalent angular-size-preserving planetary representation is appropriate.

For example, given physical eye position `E`, Earth center `C` and physical radius `R`, a distant proxy centered at `E + k(C - E)` with radius `kR` preserves the apparent planetary disk when the same positive scale factor is applied consistently. Preserve surface orientation, the launch-site location, lighting, limb geometry and the relationship to the tether.

Avoid large-coordinate jitter, depth fighting, clipping-plane transitions, sudden world rescaling and visible changes of representation.

---

## 3. Observable Action / Visible-Proof Table

The film consists of **nine five-second visual milestones within one continuous camera move**. Each milestone occupies exactly 120 frames.

The table defines visible starts, processes and results. Give each event enough screen area, time and negative space to be understood. Motion must continue through every boundary.

Focal lengths below assume a horizontal 36 mm sensor. Use them as concrete photographic targets and refine them through rendered evidence.

| Time / inclusive frames | Altitude and atmosphere | Observable start → process → visible result | Camera and focal-length choreography |
|---|---|---|---|
| **0–5s · 1–120** | Equatorial coastal launch platform, humid lower atmosphere | Begin already moving above a wet service deck or coastal access causeway. Foreground guardrails, utility pipes and maintenance equipment sweep past. The ocean, breakwaters, service cranes, clustered industrial buildings and gigantic gantry progressively separate in depth. Reveal carriage **07** secured inside the launch structure, with multiple tether strands climbing beyond the top of frame. | **24 → 32 mm.** A low, confident forward dolly rises into a lateral crane move. Let nearby structural members create strong parallax without covering the central machine. Finish at a clear three-quarter view of the carriage and its service connections. |
| **5–10s · 121–240** | Launch berth, salt haze and drifting purge vapor | Begin with a service bridge attached and mechanical jaws visibly seated against the carriage. Amber beacons begin their warning sequence. The bridge telescopes and swings away, hydraulic pistons retract, paired locking jaws separate, and residual vapor escapes the disconnected interfaces. Finish with a visible clearance gap and an unobstructed vertical launch corridor. | **32 → 46 mm.** Continue the same arc toward the guide machinery. Briefly ease the camera speed as the jaws disengage, allowing the actual contact surfaces and widening clearance to remain readable. Resume lateral movement toward the aft quarter. Keep the **07** marking and a continuous tether reference visible. |
| **10–15s · 241–360** | Ignition, liftoff and first several hundred meters | Begin with cold dark bell interiors and lingering purge vapor. Four engines ignite in a tightly coordinated sequence. Bright cores develop, exhaust shock cells form, the flame trench catches the light, and expanding steam rolls outward over the pad. A pressure front disturbs vapor and loose spray. The carriage clears the berth and the gantry begins descending rapidly through frame. | **46 → 28 mm.** Arc downward relative to the chassis, widen to contain all four propulsion assemblies, then accelerate vertically with the machine. Allow a short perceptible lag at liftoff before matching its speed. Keep the flame trench visible long enough to establish the source and direction of the exhaust. |
| **15–20s · 361–480** | Approximately 0.4–5 km, dense lower atmosphere into supersonic ascent | Begin with individual gantry decks and vehicles still identifiable below. The entire launch complex contracts into a coastal installation. The shoreline opens, ocean reflections broaden and terrain acquires aerial perspective. A transient condensation sheath and pressure-induced vapor disturbance develop around the accelerating shoulders. End with the carriage clearly above the complex and the first large cloud banks drawing near. | **28 → 34 mm.** Rise alongside **07**, progressively gaining height relative to its nose. Sweep the view downward past the hull toward the retreating coast. Let the tether, cloud approach and ground recession provide different rates of optical motion. Keep the horizon level. |
| **20–25s · 481–600** | Approximately 5–15 km, stacked cumulus and upper cloud decks | Begin outside a towering sunlit cloud bank. Enter layered vapor with a readable illuminated leading edge. The tether recedes into translucent mist, wind shear pulls luminous tendrils around the pressure hull, and the engine wash disturbs nearby vapor. Briefly soften the distant view while preserving the machine's silhouette. Burst through a brilliant broken cloud top into clear high-altitude blue, revealing a vast sculpted cloud field below. | **34 → 30 mm.** Maintain a close three-quarter tracking perspective. Drift across the sun-facing shoulder so alternating occlusion and rim lighting describe the volume. Let nearby wisps cross the lens naturally. Keep the main identification band, propulsion silhouette or tether visible through the passage. |
| **25–30s · 601–720** | Approximately 15–100 km, thinning atmosphere through the upper stratosphere | Begin with bright white cloud summits below a saturated blue sky. The cloud deck spreads into a broad textured landscape. Haze loses density, the zenith deepens through cobalt, and a curved luminous horizon emerges behind the climber. End with distinctly curved Earth, a thin blue atmospheric band and increasingly dark space above. | **30 → 24 mm.** Ease outward and above the machine. Gradually tilt from its shoulder toward the receding world while keeping a structural edge in the foreground. Widen the composition as planetary curvature becomes the dominant scale cue. Maintain camera translation and a slow continuous orbital arc. |
| **30–35s · 721–840** | Near-vacuum and time-compressed orbital transit | Begin with the final sustained engine burn against the curved planet. Exhaust opens into a wider, lower-pressure plume. The engines visibly throttle down, their luminous cores contract and extinguish, leaving hot nozzle interiors cooling unevenly. Short opposed cold-gas RCS bursts arrest residual angular motion. Earth recedes toward a recognizable globe while the tether continues upward. Finish with the carriage stabilized and distant orbital structures beginning to resolve ahead. | **24 → 36 mm.** Move around the aft quarter to retain the cutoff and individual RCS ports in view. Ease the relative camera velocity as the engines stop. Lead the camera's gaze smoothly along the tether toward the approaching station, allowing the planetary scale change to remain visible in the background. |
| **35–40s · 841–960** | Final orbital approach and transfer hub | Begin with a distant illuminated structural mass anchored to the tether. Resolve the fixed central spindle, rotating ring, spokes, open trusses, docking recesses, radiator fields and navigation lights. The carriage approaches the transfer throat under brief corrective RCS pulses. A receiving mechanism tracks its arrival while the rotating structure moves behind the stationary hub. Finish with **07** visibly aligned at the station and the ring extending far beyond the local frame. | **36 → 25 mm.** Continue along the tether, sliding obliquely toward the transfer hub. Give a truss, docking lip or radiator assembly a close parallax pass with safe clearance. Ease laterally beyond the ring's outer envelope and begin climbing above it, preparing the final reveal. Avoid losing the hub behind a foreground spoke. |
| **40–45s · 961–1080** | Orbital panorama above the complete station | Begin with convincing nearby station hardware and visible docking activity. Pull back past the ring until its complete structure, illuminated docking sectors, radial support network, tether and Earth are readable together. Reveal the planet's curved turquoise atmospheric limb, sunlit oceans, continents and swirling cloud systems. The ring continues to rotate, illuminated surfaces move through shadow and Earth shifts gently in perspective. Resolve the full composition before the fade begins. | **25 → 32 mm.** Execute a grand, smooth outward-and-upward sweep into a high oblique view. Ease toward a composed final drift around 43.2s while station rotation and planetary parallax continue. Hold the complete visual revelation through 44.4s. Fade only during **44.4–45.0s**, within frames **1066–1080**. End on black. |

### Action timing and continuity

Give the important mechanical events explicit entries in the shared cue sheet. A strong initial schedule places final clamp clearance near `9.5s`, engine ignition near `10.5s`, liftoff near `12.0s`, cloud breakout near `24.5s`, main-engine cutoff around `31.5–32.5s`, corrective jets through `34.5s`, and orbital alignment just before `40s`.

Tune these times against rendered motion. Synchronize the entire soundtrack to the resulting authoritative event times.

Keep foreground, middle-distance and distant motion alive even during deliberate camera pauses. A pause in camera acceleration can help the audience read a mechanism. The surrounding world should continue moving.

### Scope exclusions and anti-cliché rules

- Zero hard cuts, disguised cuts, dissolves, flash transitions, wipes, time jumps, camera teleports or scene resets.
- Zero HUDs, subtitles, title cards, telemetry, altitude counters, explanatory text or screen-space graphics.
- The **07** marking is physical hull paint, integrated into the surface and lighting.
- Zero game-interface targeting rings, concentric shockwave graphics, crosshairs or artificial speed lines.
- Zero flat billboard cloud banks, camera-facing smoke cards, painted sky reflections or flat planet backgrounds.
- Zero binary daylight-to-space material switches or exposure pops.
- Zero decorative lens dirt overlays, exaggerated anamorphic streaks, constant chromatic aberration or indiscriminate bloom.
- Zero unexplained floating machinery, disconnected cables, perfectly pristine industrial materials or visibly repeating primitive architecture.
- No prolonged whiteout inside clouds, empty black space holds, static end cards or early fade-outs.
- No camera shake used to conceal weak animation or missing detail.

---

## 4. Engineering, Geometry and Surface Craft

### Coastal launch complex

Build a complete spatial environment around the launch axis. The opening must immediately establish geographic location and scale.

Include several layers of construction:

- Heavy concrete caissons, pile-supported platforms, retaining walls, drainage channels, seawalls and a deeply recessed flame trench.
- A monumental steel gantry with hierarchical members, diagonal bracing, gusset plates, crossbeams, elevator shafts, ladders, catwalks and maintenance galleries.
- Telescoping service bridges, articulated umbilical arms, rotating joints, cable chains, hose bundles and hydraulic actuators.
- Water-deluge infrastructure, cryogenic pipe runs, storage tanks, utility buildings, communications equipment, access roads and service vehicles.
- A working coastal perimeter with irregular breakwaters, port cranes, piers, small vessels, wake patterns, coastal vegetation and distant landforms.

Anchor foundations to the evaluated terrain. Extend structural footings beneath the actual ground or platform surface. Use geometric intersection checks or BVH queries to verify support contacts.

Add subtle footprint-driven contact darkening, accumulated dirt at walls, runoff channels, sheltered damp areas and wheel wear. A useful starting contact mask is an exponential falloff such as `exp(-0.43 * gap_m)` with a restrained contribution.

Create ocean water with multiple directional wave bands, different wavelengths, coherent animated phase, grazing Fresnel response, wind-dependent roughness and pale turquoise shallows near the coast. Suppress unresolved short-wave slopes with distance, transferring their energy into microfacet roughness.

### Tether and guidance system

The tether must remain the visual and mechanical connection between the opening and the finale.

Construct multiple tensioned load-bearing ribbons or strands around a central guide system. Provide believable hierarchy through structural separation, protective edge rails, coupling regions, dampers, guide rollers, replaceable wear shoes and occasional service hardware.

Make the carriage visibly embrace the guide system. The upper and lower bearing assemblies must remain concentric with the tether during travel. Distinguish the retracting terrestrial launch clamps from the permanent traveling guide mechanism.

Check the following throughout the animation:

- The tether passes through the intended structural clearance.
- The four engine assemblies exhaust clear of the tether.
- Guide rollers and contact shoes remain seated.
- Released service hardware clears the moving envelope.
- The station's rotating ring never intersects its stationary spindle, tether or arriving carriage.

Represent individual strands near the camera. At greater distances, continuously reduce unresolved strand contrast toward the aggregate cable silhouette. Avoid disappearing cables, shimmering alternating pixels and a tether that resembles an infinitely thin graphic line.

### Carriage 07

Develop the hull from structural layers with distinct functions:

1. A primary load-bearing frame transferring forces between guide assemblies and propulsion mounts.
2. A central pressure vessel with segmented armor and expansion joints.
3. Reinforced collars, panel flanges, inspection ports, recessed fasteners, hinge pins, maintenance latches and service access.
4. Observation windows set into real recesses with seals, internal lighting and visible dark interior structures.
5. Thermal protection, heat shields, insulated piping, bell actuators and oxidized exhaust hardware.

Design panel seams around actual construction logic. Vary panel sizes, repair histories, paint batches and fastening schedules. Break symmetry at the level of service details while retaining a mechanically legible primary silhouette.

Apply the large `07` marking through geometry, procedural masks or internally generated texture data. Let scratches, paint thickness, panel gaps and weathering affect it naturally.

### Dual edge treatment

Eliminate razor-sharp computer-generated silhouettes and sterile reflections.

For appropriate hard-surface meshes, start with a geometry bevel:

```python
b = obj.modifiers.new("Weathered edges", "BEVEL")
b.width = 0.018
b.segments = 2
b.angle_limit = 0.65
b.harden_normals = True
```

Use approximately `0.015–0.025 m` on suitable carriage armor, truss members, pad concrete edges and orbital modules. Scale the bevel to the physical feature. Apply object scale correctly and prevent overlapping bevels on small or thin components.

In the material, additionally use a Cycles `ShaderNodeBevel` with `samples = 2`. Begin around `0.014 m` for close hardware and increase the radius appropriately for large architectural edges. Combine its normal with a restrained low-frequency surface ripple, then normalize before feeding the Principled BSDF normal.

Use this combination deliberately where it improves visible specular response. Exclude cloud vessels, water, foliage, delicate cables and inappropriate microscopic geometry.

### Multi-scale patina

Develop reusable material node groups that independently control large-scale weathering, construction variation and local wear.

For coastal steel and concrete, use anisotropic rain and exhaust streaks. A useful procedural starting point is:

```text
rain     = Noise(position * (1.0, 1.0, 0.076), scale=0.94, detail=2.4)
weather  = Noise(position, scale=0.112, detail=2.25)
stain    = smoothstep(0.49, 0.76, rain)
           * smoothstep(0.24, 0.61, weather)
           * exposure_to_weather
roughness += 0.22 * stain
```

Darken the stained albedo, introduce subtle warm fading in weathered paint and raise roughness in weather-exposed regions. Align drainage with gravity and actual ledges. Anchor moving-hull wear patterns to local geometry so they travel with the vehicle.

Give different materials different histories:

- Salt accumulation and oxide at coastal steel joints.
- Dark grease and freshly polished contact bands on guide clamps.
- Fine scratches near access panels, concentrated wear on exposed corners and fasteners.
- Heat discoloration transitioning through copper, brown, blue-black and graphite around the nozzles.
- Concrete aggregate, damp seams, expansion joints, runoff stains and chipped edges.
- Slightly varied satin and semi-gloss hull plates, with selectively replaced panels.

Keep metallic, roughness, base-color and normal variation related to the physical surface.

### Glazing and practical lights

Give observation windows and station glazing layered construction. Use recessed interior substrates, mullions, dark equipment silhouettes and occasional warm practical sources.

Introduce a tiny deterministic installation error per pane, approximately `±0.013 rad`, together with subtle continuous bow. Use a glossy coat over the substrate, varied coat roughness and a plausible `Coat IOR` around `1.5–1.78`. Carry the local pane normal into the coat normal.

Actual Cycles rays should see the surrounding geometry, sky, ocean and Earth. Never paint permanent sky reflections into the glass.

Build warning beacons and work lights with reflector cups, metal bezels, protective glazing and realistic mounting hardware. Give them smooth luminance envelopes and localized reflected illumination.

Set:

```python
mat.cycles.emission_sampling = 'NONE'
```

on decorative lights, sparse distant station windows, atmospheric airlight emitters and other predominantly non-luminous materials where appropriate. Reserve actual light sampling for sources that meaningfully illuminate the scene.

### Distance-aware detail

Use `ShaderNodeCameraData` → `View Distance`, projected feature size and lens information to attenuate unresolved contrast.

For example, gradually soften a distant panel or glazing pattern between approximately `1,350 m` and `6,500 m`, adjusted for its real dimensions and focal length. Blend a fine mask toward its spatial mean:

```text
resolved_mask = mean_mask + detail_weight * (fine_mask - mean_mask)
```

Preserve the broad silhouette, average energy and construction hierarchy. Apply equivalent filtering to fine rivets, cable strands, window grids, truss lattices and ocean slopes.

Inspect moving footage for moiré, shimmering mesh edges, speckled specular highlights and temporally unstable procedural noise.

---

## 5. Propulsion, Atmospheric Effects and Earth

### Ignition, exhaust and pressure effects

The ignition is the first major physical payoff. Build it in layers.

- Begin with dark bell interiors, subtle cooling vapor and purge activity.
- Ramp four engines through slightly staggered ignition envelopes.
- Establish luminous white-yellow cores, more transparent blue-white inner flow, warmer turbulent outer envelopes and heat-tinted nozzle walls.
- Form several diminishing and irregular Mach diamonds within the atmospheric exhaust. Make their spacing, intensity and visibility evolve with throttle and ambient pressure.
- Drive real light spill onto the flame trench, nearby steel, pipework and drifting steam.
- Send the exhaust downward into the trench, then roll steam and spray outward along the physical pad geometry.
- Express the pressure wave through displacement and density changes in vapor, spray and loose particulate fields.
- As pressure falls, widen and soften the exhaust envelope and reduce the atmospheric shock-cell pattern.
- During cutoff, contract and extinguish the plumes while retaining a short thermal afterglow at the bell interiors.

Use coherent advected turbulence, density falloff, nested emission volumes and carefully limited local lights. Preserve texture inside bright regions under AgX. Keep engine cores and surrounding clouds visibly distinct.

Cold-gas RCS vents should be smaller, shorter, directional and visibly rooted in recessed attitude-control ports. Pair their timing with slight corrections in approach attitude or lateral guidance motion. Their quick expanding vapor should dissipate into the surrounding vacuum.

### Continuous analytic sky and lighting

Build one shared World shader and a single physical `SUN` lamp.

Use a coherent sun direction throughout the film. An oblique marine sun approximately 20–35° above the initial local horizon provides a useful starting point for long structural shadows, backlit steam and readable metal edges.

Compute the solar direction, direct color, solar energy, sky gradient, haze radiance and orbital fill from the same continuous time and altitude model.

Set the Sun's angular diameter near `0.54°–0.62°`. Orient the lamp along the negative of the normalized scene-to-sun vector.

Configure world sampling:

```python
world.cycles.sampling_method = 'MANUAL'
world.cycles.sample_map_resolution = 256
```

A resolution of `128–256` is appropriate after inspection.

Separate direct illumination from the visible solar disc. Use the World shader's ray direction and its dot product with the solar vector to create a soft angular disc. Gate the intense disc with `LightPath.Is Camera Ray` and, where useful, `Is Glossy Ray`. Keep narrow direct shadow illumination under the physical Sun lamp to avoid sampling fireflies.

Construct a physically motivated atmospheric transition:

- A bright marine horizon with an exponential falloff toward the blue sky.
- A second gradual shift toward a deeper zenith.
- Broad and narrow forward-scattering lobes around the sun.
- Progressive reduction in Rayleigh and aerosol optical depth with altitude.
- A continuous cobalt-to-black transition at high altitude.
- Sparse, subtle stars emerging only where the dark sky and exposure support them.

Use separate molecular and aerosol scale-height approximations, for example `exp(-h/8000)` and `exp(-h/1300)`, with `h` in meters. Refine the resulting radiance curves through stills.

Keep directional solar illumination strong in orbit. The loss of scattered skylight should produce harder contrast while illuminated surfaces remain bright.

### Ray-type shadow fill

Maintain readable shadow-facing engineering details without lifting the camera-visible sky into gray.

At low altitude, add a cool broad sky-bounce contribution through `Is Diffuse Ray`, with a weaker reflected contribution through `Is Glossy Ray`. Attenuate the lower hemisphere appropriately.

As the vehicle ascends, continuously replace this fill with a broad Earth-facing albedo contribution derived from the apparent direction, angular extent and illuminated fraction of the planet.

Keep the camera-facing orbital background richly black. Let cool reflected ocean light, warm docking practicals and grazing sunlight define the shaded metal.

### Camera-path aerial perspective

Avoid a giant scene-spanning atmospheric volume. Terminate appropriate surface shaders with one shared Beer–Lambert aerial-perspective group.

Use `LightPath.Ray Length` or `CameraData.View Distance`, preserve a clear foreground and weight the optical depth by altitude and viewing direction.

A useful near-ground starting model is:

```text
d       = max(0, distance_m - 35)
grazing = (1 - abs(view_direction.z)) ** 4.2
beta    = 2.5e-5 + 8.0e-5 * grazing
tau     = beta * d * marine_layer_weight
T       = exp(-tau)
result  = T * surface + (1 - T) * airlight
```

For longer oblique paths, estimate the fraction of the ray inside the dense boundary layer. Preserve downward visibility through thinner air and prevent the ocean surface from washing into uniform white.

Gate the aerial-perspective mix to camera rays and selected glossy rays. Preserve indirect illumination and shadow transport.

Drive airlight RGB, visibility and altitude parameters using shared baked node values, keyframed Empty transforms or equivalent native animation. One efficient approach uses translation-only Empties as uniform shader data:

```text
world_position - empty_object_coordinates = empty_translation
```

An Empty can carry scaled airlight RGB while another stores the e-folding distance. Hundreds of surface materials can then share one immutable node graph.

The same world and surface atmosphere must work across all 1,080 frames.

### Volumetric clouds

The cloud passage must be spatially convincing in exterior views, from inside the bank and from above.

Use tightly bounded local volumetric vessels, preferably subdivision-3 icospheres stretched into irregular wind-sheared masses. Arrange clusters at multiple heights with distinct cloud bases, broad anvils, smaller detached towers and narrow translucent fringes.

A useful density construction in normalized generated coordinates `q` is:

```text
r      = length(q - (0.5, 0.5, 0.5))
body   = Noise(q, scale=5.8, detail=5.1) - 0.267 - 1.05*r
curl   = Noise(q, scale=21.0, detail=3.1) - 0.5
rim    = clamp((0.48 - r)*12, 0, 1)
mask   = rim * clamp((body + 0.54*curl)*13.6, 0, 1)
density = mask * density_scale
```

Perturb coordinates with coherent multi-octave vector noise, directional wind and local shear. Shape cloud bases and vary the large forms so individual spherical containers never become visible.

Use `Volume Scatter` with near-neutral droplets and `Anisotropy` approximately `0.32–0.60`. Add restrained density-weighted sky-bounce emission to approximate higher-order scattering within the bank. Tune density and step rate to the physical vessel scale.

Provide:

- Brilliant forward-scattered edges facing the sun.
- Cool internal shadow pockets.
- Layered light transmission through thin wisps.
- Moving gaps that reveal the tether and carriage.
- Local exhaust-driven disturbance and vapor shear.
- A distinct upper surface that recedes into a broad weather system.

Keep density exactly zero at the bounding surface. Minimize empty traversal space. Use stable world or object coordinates and deterministic advected noise.

Design the cloud passage around the camera's sightlines. Inspect it frame by frame at the point of greatest optical depth.

### Planetary Earth

Earth is a major hero asset. Build it as a genuinely curved, illuminated spatial object with coherent geography and atmospheric structure.

Construct separate interacting layers:

1. **Ocean.** Deep blue water with broad specular response, shallow coastal shelves and a sun-glitter region consistent with the physical Sun.
2. **Land.** Large recognizable continental-scale silhouettes, irregular coastlines, river-basin-scale breakup, mountain ranges, dry interiors and vegetation gradients. Use authored spherical masks and domain-warped fractal fields with coherent geographic scale.
3. **Cloud cover.** A separate elevated weather layer with cyclonic formations, long fronts, equatorial convection, scattered smaller cells and subtle shadows on the surface.
4. **Atmospheric limb.** A thin curved shell or analytic spherical-path treatment with a turquoise inner band fading into deep blue and transparent space.
5. **Illumination.** Coherent day-side shading, a soft terminator, restrained night-side detail and realistic reflected light.

Keep the launch coastline geographically anchored as the view expands. Preserve consistency between lower-atmosphere cloud fields and their orbital-scale appearance.

Compute the apparent angular radius of the planet from:

```text
angular_radius = asin(R / (R + h))
```

Use the changing apparent radius to guide camera composition. Distinguish the atmosphere's optical thickness from the planet's surface shading. Avoid a uniform neon outline.

At roughly geostationary altitude, Earth subtends approximately `17.4°` in diameter. A 32 mm lens on a horizontal 36 mm sensor gives approximately `35°` of vertical field of view, allowing a powerful full-disk composition with substantial room for the orbital station.

### Orbital station

Construct a visibly load-bearing station with a radius on the order of several hundred meters. A useful design target is a `1.2 km` outer diameter.

Include:

- A fixed central tether spindle and transfer corridor.
- Rotating ring sectors attached through a defensible bearing structure.
- Radial compression members and triangulated lattice trusses.
- Pressure modules, cargo handling equipment and irregular maintenance structures.
- Recessed docking bays with articulated doors, guidance lights and illuminated interior depth.
- Radiator panels, solar arrays, antenna clusters, service booms and occasional asymmetric additions.

Model structural depth. A ring viewed edge-on must reveal multiple decks, bracing and recessed volumes.

Animate the ring with a smooth continuous angular phase derived from absolute time. Keep the tether spine and arriving carriage mechanically compatible with the nonrotating portion. Vary window illumination at several nested scales, including station sector, module, service bay and individual pane.

For a practical final framing test, a 600 m ring radius, camera roughly 5.5 km above the ring and 1.65 km radially off axis, 32 mm lens, and optical axis approximately 6.8° away from nadir toward the tether can place the entire ring above the full Earth disk with a readable separation. Refine the actual composition against renders.

Make the tether visibly connect the station and planet. Preserve the station's deliberate rotation, the changing sun glints and the camera's residual motion through the final revelation.

---

## 6. Cinematography and Physical Shutter

### One trajectory

Implement one continuous spline for camera position, one for the look target, and coordinated curves for lens, focus and relative tracking distance.

Use cubic Hermite or equivalent smooth splines with carefully controlled tangents, continuous velocities and motivated acceleration. Parameterize by traveled distance where useful to avoid accidental speed oscillations.

The camera should feel like a highly controlled photographic instrument moving alongside an enormous machine.

- Establish scale through physically separated foreground and background layers.
- Let individual mechanisms become readable before moving past them.
- Make acceleration felt through differential parallax, background recession and evolving camera lag.
- Keep the carriage's projected size substantial during the ascent while allowing the environment enough space to transform.
- Avoid monotonously locking **07** to the exact center of frame.
- Maintain usable negative space around the tether, clamp jaws, engine exhaust, RCS jets and transfer hub.
- Inspect the trajectory for intersections with gantries, cables, cloud vessels, station spokes and docking structures.

### Horizon stability

Use a roll-free orientation convention throughout the shot. For an eye-to-target displacement `delta`, a useful Blender XYZ Euler representation is:

```python
yaw = math.atan2(-delta.x, delta.y)
tilt = math.atan2(delta.z, math.hypot(delta.x, delta.y))
rotation = (math.pi / 2 + tilt, 0.0, yaw)
```

Unwrap all angular branches continuously while generating the baked trajectory. Use `Euler.make_compatible()` or equivalent angle unwrapping for neighboring control samples.

Prevent the camera from passing directly through a vertical look-direction singularity. Maintain a controlled lateral offset as the final composition approaches nadir.

Avoid sudden branch changes from repeated unconstrained `to_track_quat(...).to_euler()` conversions.

### Shutter

Use physical 180° motion blur:

```python
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.5
```

At 24 fps this represents approximately a `1/48s` exposure.

Evaluate moving geometry and camera transforms at the shutter's opening, center and closing samples, approximately `f - 0.25`, `f`, and `f + 0.25` for centered exposure. Bake sufficient subframe detail for rapid rotations, clamp motion and acceleration.

Use a teleport guard during trajectory validation. A large transform jump across the shutter with the middle pose coincident with one endpoint can indicate an accidental visibility reset or discontinuous transform. For example, investigate jumps exceeding `max(2 m, 0.02 * length(mid_position))` when the middle pose lies within `0.05 m` of one endpoint.

Correct unintended discontinuities at their source. Never permit an object to smear across the screen because it was teleported to a staging location.

Clamp the shutter only at the actual film boundaries where necessary. All eight internal milestone boundaries must retain continuous motion and exposure.

Review the projected displacement of the hero during shutter exposure. Fast background streaking should coexist with readable hull structure and stable camera tracking.

---

## 7. Unified Cycles and Optical Pipeline

Use one centralized rendering configuration shared by the entire production.

### Final Cycles settings

A strong starting configuration is:

```python
scene.render.engine = 'CYCLES'
scene.cycles.device = 'GPU'

r = scene.render
r.resolution_x = 1920
r.resolution_y = 1080
r.resolution_percentage = 100
r.fps = 24
r.fps_base = 1.0
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
r.image_settings.color_depth = '8'
r.use_motion_blur = True
r.motion_blur_shutter = 0.5

scene.frame_start = 1
scene.frame_end = 1080

c = scene.cycles
c.samples = 48
c.seed = 48123
c.use_animated_seed = False
c.max_bounces = 8
c.diffuse_bounces = 3
c.glossy_bounces = 4
c.transmission_bounces = 6
c.transparent_max_bounces = 8
c.volume_bounces = 2
c.use_denoising = True
c.denoiser = 'OPENIMAGEDENOISE'
```

Use **32–64 final samples**, selected through representative motion and noise tests. Favor the higher end for difficult cloud, glossy-metal and exhaust regions. Evaluate adaptive sampling with a meaningful minimum sample count and a conservative threshold.

Enable GPU denoising where supported:

```python
if hasattr(c, "denoising_use_gpu"):
    c.denoising_use_gpu = True
```

Enable denoising on the active view layer. Inspect fine neighboring cables, truss members, cloud wisps and textured metal for denoiser instability.

Use a fixed seed and `use_animated_seed = False` across the entire film.

### Color management

Lock:

```python
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0
```

Set these values once. Control brightness and contrast through lighting, material response and physically motivated atmosphere.

Avoid per-milestone exposure compensation, changing view transforms, automatic brightness normalization and double application of the display transform.

### Optical finish

Use a restrained compositor:

```text
Render Layers
    → subtle Z-buffer Defocus where appropriate
    → high-threshold Fog Glow
    → Composite
```

Enable the Z pass and GPU compositor when supported:

```python
scene.render.use_compositing = True
scene.render.compositor_device = 'GPU'
scene.view_layers[0].use_pass_z = True
scene.use_nodes = True
```

Use physically motivated depth of field. A useful starting range for Z defocus is `f_stop = 8–32`, `blur_max = 0.45–3.0 px`, and `use_preview = False`. Keep focus tied smoothly to the actual photographic subject. Inspect depth discontinuities, transparent effects and silhouettes. Avoid stacking strong optical DOF and strong compositor defocus.

For halation:

```python
glare.glare_type = 'FOG_GLOW'
glare.quality = 'HIGH'
```

| Control | Target range |
|---|---|
| Threshold | `3.2–4.5` |
| Strength | `0.035–0.075` |
| Size | `0.22–0.38` |

Use the relevant Blender 4.x node inputs or version-compatible properties. Check the installed API and rendered response during Stage 0.

Limit glow to genuinely bright emission and specular peaks. Engine cores, amber beacons and orbital glints should retain crisp centers with a slight photographic halo. Steel, cloud shadows and ordinary white paint must retain their local contrast.

The compositor must never turn the scene into a milky luminous wash.

---

## 8. Synchronized 45-Second Stereo Soundtrack

Create an original procedural aerospace soundtrack in Python and NumPy using the same timing module as the picture.

Use a preferred sample rate of `48,000 Hz`, producing exactly `2,160,000` stereo sample frames for 45 seconds. At `44,100 Hz`, produce `1,984,500` stereo sample frames.

Use deterministic synthesis, smooth envelopes, coherent oscillator phase and band-limited noise. Derive event sample indices from the shared clock:

```python
sample_index = round(event_time_seconds * sample_rate)
```

At 48 kHz, each video frame corresponds to exactly 2,000 audio samples.

### Three continuous stems

**Environmental ambience**

Develop a spatial marine wind bed, distant surf, vibrating industrial infrastructure, machinery ventilation and subtle port activity. Transition into atmospheric airflow, buffeting, high-altitude thinness and finally a quieter interior or structure-borne orbital presence.

**Mechanical and propulsion foley**

Build distinct layers for warning beacons, hydraulic motors, piston travel, metal latch impacts, purge valves, engine startup, combustion roar, low-frequency structural vibration, launch-pad reflections, aerodynamic pressure, cloud shear, engine cutoff, attitude-control jets and station mechanisms.

Use tonal resonances over shaped noise, multiple attack and decay scales, filtered transient reflections and subtle stereo movement. Tie all important sounds to visible causes.

**Cinematic harmonic score**

Compose an evolving original orchestral/synth score with a recognizable motif. Use low brass-like harmonic stacks, bowed-string textures, evolving pads, restrained percussion, harmonically related sub-bass and upper-register shimmer. Let a musical phrase established at ground level return in broadened form at the orbital revelation.

Preserve headroom for mechanical transients. Give the cutoff emotional weight by changing density and harmony while keeping the soundtrack continuously present.

### Cue sheet

| Time | Environmental and mechanical sound | Musical development |
|---|---|---|
| 0–5s | Coastal wind, distant surf, low machinery hum, occasional metal resonance | Establish the low harmonic foundation and a sparse ascending motif. |
| 5–10s | Spatial warning pulses, hydraulic whine, bridge travel, locking impacts, valve release | Introduce tension through a repeating low pulse and rising upper partials. |
| 10–15s | Ignition transients, four developing combustion layers, deep launch rumble, delayed pad reflections and deluge hiss | Expand the bass and orchestral register around liftoff. |
| 15–20s | Building aerodynamic rush, pressure buffeting, structural vibration and receding ground reflections | Increase rhythmic propulsion and harmonic momentum. |
| 20–25s | Layered vapor hiss, muffled cloud passage, turbulent wind and a bright breakout | Open the harmony as the carriage clears the cloud field. |
| 25–30s | Airflow progressively thins while mechanical vibration and engine tones remain | Lengthen the musical phrases and introduce spacious upper strings. |
| 30–35s | Throttle reduction, distinct cutoff, resonant mechanical decay, short directional RCS impulses | Remove much of the percussion and expose the sustained harmonic bed. |
| 35–40s | Structure-borne approach sound, restrained corrective pulses, bearing resonance and docking machinery | Reintroduce the motif with a broader harmonic resolution. |
| 40–45s | Soft station ambience and continuing mechanical presence | Reach the full orchestral revelation, sustain it clearly, then fade from 44.4s only. |

Model the transition into vacuum through a shift toward structure-borne sound, intimate onboard mechanical cues and non-diegetic score. Reduce external aerodynamic sound continuously with density.

### Mastering and verification

Master the finished stereo mix to:

- Integrated loudness approximately **−16 LUFS**.
- True peak **≤ −1 dBTP**, including after AAC encoding.
- Overall RMS **> −48 dBFS**.
- RMS **> −54 dBFS in every individual five-second window**.
- Fewer than **1% clipped samples**, with effectively zero clipping as the production target.
- Finite samples throughout both channels.
- A smooth final fade only over `44.4–45.0s`.

The nine mandatory audio windows are:

```text
0–5     5–10    10–15
15–20   20–25   25–30
30–35   35–40   40–45 seconds
```

Compute each window's RMS directly from decoded floating-point stereo samples. Check both channels for dropout and accidental duplication.

Verify loudness using FFmpeg:

```bash
ffmpeg -hide_banner -i out/audio/master.wav \
  -filter_complex ebur128=peak=true -f null -
```

Repeat the measurement on the encoded AAC stream. Inspect waveform and spectrum images using `showwavespic` and `showspectrumpic`. Listen to or otherwise inspect the synchronization of clamp release, ignition, liftoff, cloud breakout, cutoff, RCS and station arrival against the cue sheet.

---

## 9. Five-Stage Gated Production Workflow

Work through the following stages on **one unified codebase**. Keep preview output physically separate from production frames.

A practical set of quality tiers is:

| Tier | Resolution | Samples | Purpose |
|---|---:|---:|---|
| `board` | 960×540 | 3 | Coarse geometry, camera path, large-scale staging |
| `still` | 1280×720 | 16 | Scale, silhouettes, material separation and key poses |
| `preview` | 960×540 | 6 | Continuous motion, timing and temporal inspection |
| `look` | 1280×720 | 40 | Final geometry, lighting, surface and atmospheric development |
| `final` | 1920×1080 | 32–64 | Full production render |

Keep the clock, camera trajectory, spatial relationships, color management and physical shutter consistent across tiers. The refined preview and final should share the same production geometry and material design.

### Stage 0 — Environment and Cycles proof of life

Before production rendering:

1. Verify the actual Blender version, Cycles devices, GPU backend, NumPy, FFmpeg and FFprobe.
2. Construct a minimal scene containing matte, glossy metallic and glazed objects with an emissive highlight, Sun lighting and a small volumetric element.
3. Exercise GPU rendering, GPU OpenImageDenoise where supported, AgX, the Z pass, the compositor and RGB PNG output.
4. Render a short moving sequence to verify shutter behavior and temporal stability.
5. Decode and measure every test image. Confirm the expected image dimensions, meaningful illumination and changing pixels.
6. Save and reopen a small animated `.blend`. Confirm that sparse out-of-order frames evaluate correctly without the construction script.

**Gate:** actual GPU-rendered pixels, correct display transform, stable motion and functioning image validation.

Check decoded frames for black images even when Blender exits successfully.

### Stage 1 — Layout and sparse animatic

Build the major silhouettes and spatial relationships first.

Render at least the nine representative frames:

```text
60, 180, 300, 420, 540, 660, 780, 900, 1020
```

Also inspect the opening, the final composition before fade, and start/middle/end frames for each milestone.

Create an annotated 3×3 contact sheet. Use frame numbers, timecodes and concise external annotations. Keep all annotations outside the film.

Review:

- Carriage size relative to gantry, service infrastructure, clouds and station.
- Tether alignment and uninterrupted mechanical continuity.
- Sightlines to the clamp separation, ignition, exhaust, cutoff and orbital transfer.
- Ground foundations, shoreline depth, foreground parallax and horizon stability.
- The camera's continuous trajectory through all nine milestones.
- Whether every milestone has an immediately recognizable visual identity.
- Whether the final frame contains the entire station and Earth with a balanced composition.

Render low-sample moving previews around the most demanding transitions. Inspect adjacent frames around `120→121`, `240→241`, `360→361`, `480→481`, `600→601`, `720→721`, `840→841` and `960→961`.

**Gate:** the full journey reads clearly from the blockout, including every important action and its result.

### Stage 2 — Multi-round look development

Develop final geometry and materials through repeated rendered stills.

For each round, archive a separate review directory containing:

- An annotated nine-panel contact sheet.
- Start/middle/end comparisons for difficult actions.
- Native-resolution 1:1 crops.
- Short contiguous motion tests with the final geometry.
- A brief issue ledger recording what changed and which frames demonstrate the result.

Required close-up inspection subjects:

1. Hydraulic clamp contact, separation and gantry clearance.
2. Riveted **07** hull plates, weathering, seams and observation glazing.
3. Engine bells, thermal discoloration, plume structure and flame-trench illumination.
4. Cloud-edge scattering, internal density, silhouette retention and vapor shear.
5. Tether detail at near, middle and far distances.
6. Orbital truss bearings, docking recesses and practical-light response.
7. Earth's coastline, cloud bands, terminator and atmospheric limb.

Inspect representative 1080p motion clips at final samples. Measure actual render time, VRAM consumption and compositor overhead, especially during cloud passage and the high-density station approach.

**Gate:** the close-up detail survives final resolution, the image remains coherent in motion and the rendering strategy is production-feasible.

### Stage 3 — Independent blind visual review and anti-CG loop

Assign an independent visual reviewer wherever possible. Supply rendered contact sheets, close-up crops and contiguous clips without implementation explanations or author self-assessments.

**Judge strictly from the pixels.** The reviewer should describe what is visibly present, identify ambiguous contacts separately from confirmed intersections, and flag intended actions that cannot be understood from the image.

If an independent reviewer is unavailable, perform a separate visual-only review pass before returning to the implementation.

Single stills cannot establish motion smoothness, timing, sliding, flicker or temporal continuity. Inspect moving sequences and adjacent-frame comparisons for those properties.

Maintain an issue ledger with frame ranges, visible evidence, severity, proposed correction and verification result.

Specifically hunt for:

- Floating foundations, clamp gaps, unsupported structures or intersecting machinery.
- Razor-sharp edges, overly uniform plastic surfaces, sterile materials and repeated detail patterns.
- Miniature-looking architecture, weak scale references and empty middle distance.
- Overly broad bloom, clipped highlights, muddy shadows and unreadable dark metal.
- Spherical cloud blobs, box boundaries, homogeneous vapor or flat cloud layers.
- Visible switches between atmospheric representations.
- Camera roll pops, acceleration discontinuities, foreground occlusion and uncomfortable near-misses.
- Disappearing cables, truss moiré, water sparkle and single-frame specular fireflies.
- Planetary texture repetition, a flat-looking Earth or a uniformly glowing limb.
- Missing visual consequences of mechanical actions.
- Any moment that looks like a procedural demonstration, game interface or static model turntable.

Correct the underlying geometry, shader, light, motion or composition. Re-render the same evidence frames and compare them against the previous round.

Repeat until the principal visual defects are resolved. Then benchmark a representative set of approximately 64 final-spec frames distributed across all nine milestones, including the most expensive volume and station frames.

Freeze the approved production configuration and source manifest with a reproducible content hash. Prevent stale preview images or mixed revisions from entering the final render.

**Gate:** independent pixel review, resolved high-priority issues, stable motion, acceptable resource use and a frozen final configuration.

### Stage 4 — Full render, audit and delivery

Render all 1,080 production frames at full resolution, synthesize and master the complete soundtrack, run automated preflight, correct any defects, encode the master and decode the delivered file for verification.

A sparse preview, successful build or partial sequence is never the final deliverable.

---

## 10. Blender rendering

Render on the available compatible hardware. Each frame can be generated independently.

Use `"${BLENDER:-blender}"` to select the local Blender executable.

### Cycles device selection

Explicitly enable the available compatible GPU devices. Probe the supported backends, using CUDA or OptiX on NVIDIA and HIP or Metal where appropriate. Refresh the Cycles device list after selecting a backend.

An illustrative initialization pattern is:

```python
prefs = bpy.context.preferences.addons["cycles"].preferences
scene.render.engine = 'CYCLES'

selected = []
for backend in ("CUDA", "OPTIX", "HIP", "METAL"):
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        devices = [d for d in prefs.devices if d.type == backend]
        if not devices:
            continue
        for d in prefs.devices:
            d.use = d.type == backend
        selected = True
        scene.cycles.device = 'GPU'
        break
    except (TypeError, RuntimeError, AttributeError):
        continue

if not selected:
    scene.cycles.device = 'CPU'

```

Enable **all matching GPUs visible to the current process**. Respect the launcher's per-worker device isolation. Avoid hardcoding a single GPU ordinal or overwriting the worker's device mask.

Verify actual GPU use in the rendering process. Cycles device preferences may be process-specific. Ensure the chosen workflow configures each rendering worker correctly. Use CPU fallback only when a compatible GPU backend genuinely cannot be initialized.

### Method 1 — Preferred two-step baked `.blend`

Build the entire animated scene once:

```bash
"${BLENDER:-blender}" --background --python-exit-code 1 --python build_scene.py
```

`build_scene.py` must create and save a self-contained `scene.blend` at the repository root.

Bake or embed:

- All 1,080 frames of carriage, gantry, clamp, tether and station motion.
- The continuous camera path, compatible rotations, lens and focus curves.
- Solar direction, atmospheric radiance, haze and cloud behavior.
- Engine throttle, exhaust density, illumination and RCS timing.
- All material animation and procedural control objects.
- The definitive geometry, modifiers, shaders and compositor.
- Cycles settings, output format and frame range.
- Any generated image data required by the scene.

Use native keyframes, F-curves, shape keys, keyframed shader inputs, animated Empties and safe native drivers as appropriate.

The saved `.blend` must independently evaluate every frame. No external asset references, unbaked sequential physics or Python `frame_change` handlers may be required during rendering.

Then execute:

```bash
"${BLENDER:-blender}" --background scene.blend -s 1 -e 1080 -o //out/frames/frame_#### -a
```

The animation command renders the complete sequence. Parallel workers can divide the frame range into disjoint sets.

When using a parallel launcher, let it assign the frames once.

### Method 2 — Alternative shard-aware Python renderer

If the production genuinely requires a Python rendering driver, honor the provided environment variables:

```python
import os

SHARD_INDEX = int(os.environ.get("FRAME_WORKER_INDEX", "0"))
SHARD_COUNT = int(os.environ.get("FRAME_WORKER_COUNT", "1"))

assert SHARD_COUNT >= 1
assert 0 <= SHARD_INDEX < SHARD_COUNT

frames = [
    f for f in range(1, 1081)
    if (f - 1) % SHARD_COUNT == SHARD_INDEX
]
```

Render only the assigned frames. All workers must share the same immutable scene configuration, seed, timing and asset definitions.

Use worker-specific temporary files followed by `os.replace()` after successful validation. Avoid overlapping writes, duplicate synthesis and concurrent encoding. Perform global preflight and assembly once, after every worker has completed.

Monitor VRAM accumulation. If persistent scene data or compositor contexts exhibit sustained growth, use `scene.render.use_persistent_data = False` or rotate Blender processes periodically, for example after 20–40 frames per process, while preserving exact shard ownership.

### Fast preview path

Provide a single-GPU look-development route before launching the full production.

For example, support a preview build through:

```bash
PREVIEW=1 "${BLENDER:-blender}" --background \
  --python-exit-code 1 --python build_scene.py
```

Then render the sparse preview set from the preview scene:

```bash
"${BLENDER:-blender}" --background preview.blend \
  -o //out/preview/frame_#### \
  -f 60,180,300,420,540,660,780,900,1020
```

Use dedicated output directories for each quality tier and revision.

The final `bash render.sh` must always clear stale preview frames from the production path, select the definitive production configuration and build everything needed from source. It must succeed in a clean workspace with no preexisting `.blend`, rendered frames, audio or cached assets.

---

## 11. Automated Preflight and QA Gates

Implement executable checks that inspect actual source PNG pixels, temporal behavior, decoded audio and the final MP4.

Write machine-readable summaries under `out/qa/`, including frame measurements, anomalies, audio statistics and final media verification.

### 11.1 Frame integrity

Enumerate exactly:

```text
out/frames/frame_0001.png
...
out/frames/frame_1080.png
```

Require one valid production image for every frame number.

Reject:

- Missing frames, duplicate frame numbers or inconsistent ordering.
- Wrong resolution, color format, bit depth or interlacing.
- Invalid PNG signatures, corrupt chunks, CRC mismatches, truncated IDAT data, incomplete decoding, invalid scanlines or trailing garbage.
- Unexpected preview resolution, mixed production settings or stale revision data.
- Any image that fails full pixel decoding.

Use Pillow where available, or implement PNG structural validation with standard-library `struct`, `zlib` and CRC checking, followed by FFmpeg pixel decoding.

Calculate and record both the file SHA-256 and the SHA-256 of decoded RGB pixels.

### 11.2 Black-frame and overexposure detection

Compute display-referred Rec.709 luma in 8-bit units:

```python
Y = 0.2126 * R + 0.7152 * G + 0.0722 * B
```

Reject any unintended frame satisfying:

```text
mean_luma < 2.5
mean_luma > 253
peak_luma <= 3
fraction_of_pixels_with_luma_0_to_3 >= 0.9999
```

A successful render may still produce a black image. Check decoded pixel values.

Prefer to render and validate all 1,080 **unfaded** exposures, then apply the deliberate final fade during controlled finishing. This allows every original exposure to pass the same black-frame gate.

If the fade is baked into the scene, explicitly verify the expected terminal luminance envelope against independently validated unfaded references. Only the intentionally faded tail may receive an exception.

On detecting a bad frame, rerender its exact absolute frame number with the approved configuration. Investigate recurrent compositor failures and use a verified compatible compositor fallback if necessary.

Never substitute a neighboring frame, duplicate an earlier exposure or interpolate missing production images.

### 11.3 Exact duplicate and frozen-motion detection

Require decoded RGB SHA-256 uniqueness across all non-fade frames, including nonadjacent duplicates.

Downsample each frame to `256×144` Rec.709 luma for temporal analysis. Convert to floating point before differencing.

Measure:

```text
md(f)    = mean(abs(Y[f] - Y[f-1]))
md4(f)   = mean(abs(Y[f] - Y[f-4]))
md16(f)  = mean(abs(Y[f] - Y[f-16]))
pulse(f) = mean(abs(Y[f] + Y[f-2] - 2*Y[f-1]))
```

Also record:

- Mean and percentile luminance.
- Sky-region brightness.
- Changes in average frame brightness.
- The largest mean change across a `16×9` tile grid.
- The location of the most rapidly changing tile.
- Estimated image displacement and abrupt changes in displacement, where practical.
- Camera position, orientation, focal length, solar direction and altitude from the shared timing model.

Detect near-freezes when four consecutive one-frame differences fall below approximately `0.035` in 8-bit luma units. Investigate longer low-motion windows using the four- and sixteen-frame measurements.

For temporal anomaly detection, use a rolling neighborhood of approximately ±12 frames. Compare the current metric with the local median and median absolute deviation. A useful starting rule is:

```text
limit = min(cap, max(floor, factor*median, median + 12*MAD))
```

| Metric | Floor | Cap | Median multiplier |
|---|---:|---:|---:|
| One-frame mean difference | 1.5 | 14 | 2.5 |
| Three-frame second difference | 3 | 26 | 2.3 |
| Mean luminance step | 1.5 | 7 | 4.0 |
| Sky luminance step | 2 | 9 | 4.0 |
| Maximum tile change | 18 | 100 | 2.6 |

Generate diagnostic strips around flagged frames. Inspect full-resolution crops for isolated black triangles, bright corner flares, disappearing geometry, broken cloud boundaries, shadow discontinuities, denoiser failures and specular flicker.

Distinguish intentional ignition or RCS transients from rendering faults using the event timing and visible spatial evidence. Reject unresolved flicker, localized glitches, camera jumps and frozen motion.

This film has **zero cut boundaries**. Compare all 1,079 adjacent frame pairs. Never exempt the eight milestone boundaries.

### 11.4 Blind-verifier visual coverage

Measure all nine five-second windows using representative image pairs at:

```text
2.50s  /  3.75s
7.50s  /  8.75s
12.50s / 13.75s
17.50s / 18.75s
22.50s / 23.75s
27.50s / 28.75s
32.50s / 33.75s
37.50s / 38.75s
42.50s / 43.75s
```

With the specified frame clock these correspond to:

```text
61/91, 181/211, 301/331, 421/451, 541/571,
661/691, 781/811, 901/931, 1021/1051
```

At each pair, verify:

- Meaningful nonblank imagery, with luma mean above `5` and standard deviation above `8`.
- Clear intra-segment motion, with mean absolute image difference above `1.0`.
- Strong macro-level visual differences between major phases of the journey.

Specifically compare milestones `1↔3`, `3↔5`, `1↔5`, `1↔9`, `5↔9` and the remaining adjacent milestones. Require the major phase comparisons to comfortably exceed `8.0` in mean absolute 8-bit image difference, with pronounced spatial differences across the journey.

Aim for substantial margins through genuine changes in perspective, environment, action, foreground scale, atmospheric appearance and lighting.

Noise, artificial flashing, jitter, arbitrary color shifts and inserted graphics are unacceptable sources of measured motion.

### 11.5 Fade handling

The final fade may occupy only `44.4–45.0s`, within the frame intervals covered by `1066–1080`.

Frame 1066 begins at `44.375s`, so preserve its full-strength image at the frame timestamp. Begin attenuation at the precise shared fade time. Use a smooth envelope toward black and ensure the last delivered frame is black.

Keep the analytically animated station and camera moving under the fade. Apply a corresponding smooth audio envelope using exact sample timing.

When finishing outside Blender, retain the validated unfaded frames and generate a separate delivery sequence or apply the fade during encoding. Compare the decoded MP4 against the correctly faded reference.

### 11.6 Audio gate

Decode the finished soundtrack to floating-point stereo samples and verify:

- Exactly 45 seconds of intended program audio.
- Two active channels and a correct sample rate.
- No NaNs or infinities.
- Overall RMS `> -48 dBFS`.
- Every five-second window RMS `> -54 dBFS`.
- Clipping fraction `< 1%`.
- Integrated loudness approximately `-16 LUFS`.
- True peak `≤ -1 dBTP`.
- Correct alignment of the mechanically significant sound cues.
- No premature fade or silent window.

Account for AAC encoder delay and padding using the container timestamps and decoded program duration.

---

## 12. Color-Accurate Encoding and Full Decode Verification

Convert the display-referred RGB PNG sequence into a high-quality BT.709 H.264 delivery master with explicit range and color metadata.

The following command illustrates the required conversion. It assumes `out/encode/` contains the validated delivery frames with the intentional terminal fade applied, and `out/audio/master.wav` contains the mastered stereo program.

```bash
ffmpeg -nostdin -y -hide_banner -xerror \
  -framerate 24 -start_number 1 -start_number_range 1 \
  -i out/encode/frame_%04d.png \
  -i out/audio/master.wav \
  -map 0:v:0 -map 1:a:0 \
  -fps_mode:v passthrough \
  -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709" \
  -c:v libx264 -crf 14 -preset medium \
  -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 \
  -video_track_timescale 60000 \
  -c:a aac -b:a 320k -ar 48000 -ac 2 \
  -t 45.0 -movflags +faststart \
  out/final.pending.mp4
```

Use a high-quality CRF in the approximate range `13–16`. Preserve the explicit full-range RGB to limited-range BT.709 conversion, `yuv420p` format, BT.709 primaries, transfer and matrix signaling, and `+faststart`.

Do not encode a previously compressed preview. Encode directly from the validated production images and mastered audio.

### Probe the encoded container

Run:

```bash
ffprobe -v error -count_frames \
  -show_streams -show_format \
  -of json out/final.pending.mp4
```

Assert:

| Field | Required value |
|---|---|
| Video codec | `h264` |
| Width | `1920` |
| Height | `1080` |
| Pixel format | `yuv420p` |
| Frame rate | `24/1` |
| Decoded video frames | `1080` |
| Program duration | `45.0s` |
| Color range | `tv` |
| Color space | `bt709` |
| Color primaries | `bt709` |
| Color transfer | `bt709` |
| Audio codec | `aac` |
| Audio channels | `2` |
| Audio sample rate | `48000` or `44100` |

### Decode every frame

Perform a complete decode with FFmpeg error detection enabled:

```bash
ffmpeg -nostdin -hide_banner -xerror \
  -err_detect explode \
  -i out/final.pending.mp4 \
  -map 0:v:0 -map 0:a:0 \
  -f null -
```

Use `showinfo`, frame-level FFprobe output or an equivalent programmatic decoder to verify actual presentation order and content.

Require:

- Exactly 1,080 decoded video frames.
- First displayed video timestamp of zero.
- Every frame's presentation timestamp equal to `n / 24`, with `n = 0…1079`.
- Consistent `1/24s` displayed frame duration.
- Correct dimensions, pixel format and color metadata across the sequence.
- No unexpected duplicated decoded frames or frozen windows.
- No decoder errors, truncated ending, unexpected streams or audio drift.

For content verification, create a `96×54` Rec.709 luma reference from each source image. Extract the corresponding decoded luma plane, convert limited-range luma back to full-range units with the equivalent of:

```text
Y_full = clamp((Y_limited - 16) * 255 / 219, 0, 255)
```

Use consistent area resampling and compare the thumbnails. Target a per-frame mean absolute luma error of `≤ 3` code values. Investigate any larger difference for frame misordering, incorrect levels, color conversion, unintended filtering or corruption.

Repeat the nonblank, temporal, macro-distinctness and audio-window checks on the decoded delivery.

Only after successful verification, atomically publish:

```python
os.replace("out/final.pending.mp4", "out/final.mp4")
```

---

## 13. Final Acceptance

The production is complete only after you have actually run **`bash render.sh`**, rendered the full sequence, passed automated preflight, encoded the soundtrack and picture, and verified the finished MP4.

Inspect a final contact sheet extracted from the delivered MP4 itself. Confirm all nine milestones from decoded pixels.

- [ ] The opening immediately establishes a believable equatorial coastal megastructure.
- [ ] Carriage **07** is identifiable, detailed, mechanically connected and consistently scaled.
- [ ] The service gantry retracts, physical clamps release and warning beacons operate visibly.
- [ ] Four engines ignite with convincing shock structure, reflected illumination, pressure disturbance and backlit pad steam.
- [ ] The carriage ascends along the tether while the coastline and launch complex visibly shrink.
- [ ] The camera penetrates genuinely volumetric, layered, sunlit clouds with readable vapor shear.
- [ ] The atmosphere continuously thins from marine daylight through cobalt into orbital darkness.
- [ ] Planetary curvature emerges naturally and persists without scale or lighting discontinuities.
- [ ] Booster cutoff and directional cold-gas stabilization have clearly observable consequences.
- [ ] The arriving carriage, stationary tether spindle and rotating station remain mechanically coherent.
- [ ] The final pull-back reveals the entire rotating station, docking bays, tether and luminous full Earth.
- [ ] One unbroken camera trajectory connects all 1,080 frames without a cut, teleport or orientation flip.
- [ ] Every five-second milestone is visually distinct, richly illuminated and continuously animated.
- [ ] Every five-second audio window contains synchronized, active stereo sound.
- [ ] The only fade occurs during the last 0.6 seconds.
- [ ] All source PNGs pass integrity, luma, uniqueness and temporal checks.
- [ ] The final MP4 passes FFprobe inspection, full video and audio decoding, BT.709 verification and synchronization checks.
- [ ] The repository rebuilds offline through the executable root-level `render.sh`.
- [ ] The verified delivery exists at **`out/final.mp4`**.

Keep the reproducible source, shared production conventions, timing design and QA evidence in the workspace. Report the actual render configuration, GPU utilization, measured delivery properties and any remaining limitations honestly.

**The finished film should make the viewer feel the distance traveled. Begin close enough to see grease on a locking jaw. End far enough away to see the entire Earth suspended beneath the same machine.**
