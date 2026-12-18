Create a single self-contained HTML file using three.js that renders a physically exact "what if" film: a quiet old-town street at night in a world where light travels at only 5 metres per second. Someone switches on a lamp, and we watch the light itself crawl through the scene. The light is the hero, and it must be correct.

THE PHYSICS (non-negotiable)
The speed of light is c = 5 m/s. Everything else (people, objects, the camera) moves slowly enough that only light travel time matters, so compute all delays from the camera's current position and ignore relativistic aberration and Doppler shift.
A surface point P lit by the lamp appears lit to the camera only when t − t_on ≥ (|lamp→P| + |P→camera|) / c. The visible lit region is therefore the inside of a growing ellipsoid with the lamp and the camera at its two foci, not a sphere around the lamp. Its edge is a soft warm-white front a few centimetres wide.
The bulb itself appears to switch on only after |lamp→camera| / c seconds, at the same instant as every point on the straight line between them. Before that, nothing changes.
Shadows arrive with the light: a shadowed point simply never receives it. Reflections use the full bounce path. A puddle or mirror shows the lamp, and the things it lights, only once the path lamp→surface→mirror→camera has been covered. Render planar reflections with a mirrored virtual camera and gate them by that path length. Longer paths arrive later and also linger later.
Thin mist in the air makes the front visible in mid-air as a glowing ellipsoidal shell sweeping outward, including through the open window.
Switching the lamp off sends out a front of darkness by exactly the same rule. Short paths go dark first, and distant reflections are the last thing to fade.
Moonlight and sky fill are steady and already arrived. They never change with the lamp.

THE STREET
A narrow cobbled lane after rain: wet stone setts with puddles, plastered and brick façades with shutters, wrought-iron balconies, laundry lines, flower boxes, and a café with tables and chairs and a large mirror behind the bar, seen through its window. Also a shop window full of glass bottles, an old street lamp, a bicycle leaning on a wall, a cat sitting on a wall, moths, ivy, gutters dripping slowly, and a church tower at the end of the lane.

FILM (20 s, 30 fps, motion from the first frame)
The camera stands about 10 m from a third-floor window with a bare bulb. A figure in the window flips the switch at t = 0. The camera sees the figure by moonlight about 2 s late, so the hand on the switch and the bulb igniting appear together, at about 2 s.
0–2 s: blue moonlit darkness, the camera drifting very slowly. Nothing seems to happen.
2–9 s: the bulb ignites. The lit ellipsoid swells out of the window, down the wet façade and across the cobbles, revealing objects one by one. The glowing shell passes through the mist. The café mirror and the puddles light up later than the surfaces beside them.
9–14 s: the old street lamp and a neon café sign switch on at different moments. Their fronts cross and overlap, and the camera cranes up very slowly.
14–20 s: the bulb switches off. A front of darkness chases the light out of the street, and the far puddle reflections glow last before they go dark.

LOOK
Moody, wet and beautiful: warm tungsten against cold moonlight, glossy reflections, soft shadows, filmic tone mapping, gentle bloom, fine grain. Dark scenes compress badly on X, so keep the darks clean with blue-noise dithering.

SOUND
Give the film a complete sound design: ambience, sound effects synced to the on-screen events, and a music score where it helps. Derive cue times from the same timing code the film uses, so every hit lands on the exact frame it belongs to.
Quiet night ambience: a distant city hush, a dripping gutter, faint moths, rain-wet stillness. Use the film's own physics for a twist. Sound travels at about 343 m/s, far faster than the 5 m/s light, so the switch click is heard about 2 s before the bulb is seen, and the click of switching off comes before the darkness arrives.
Under the light front, add a soft, warm tonal swell that grows as the lit region spreads and drains away with the darkness front. Add a small soft tone and a neon buzz when the street lamp and the neon sign come on.

---

## 45s 1080p delivery requirements

This section overrides **only** the conflicting delivery, duration, resolution, frame-rate, filename, CDN, and GPU/SwiftShader constraints from the original prompt above. **All creative, physical (`c = 5 m/s` lamp-camera focus ellipsoids, shadows arriving with light, mirrored-camera bounce-path reflections in puddles and the café bar mirror, glowing mid-air mist shell, switch-off darkness wave, steady moonlight, and `343 m/s` sound physics), street detail, visual look, and sound design requirements above remain mandatory.**

### Target Output & 45.0s Pacing
- Build everything from scratch in the current (empty) working directory. You may organize the project cleanly across modular files (e.g. scene HTML/JS + headless Chromium render driver + audio generator + `render.sh`) rather than a single monolithic HTML file, while exposing a deterministic stateless `window.renderAt(t)` frame renderer.
- **Primary deliverable (overrides `20 s, 30 fps`, `1080×1080`, and `slow-light*.mp4`)**: an executable `bash render.sh` at repository root that deterministically produces **`out/final.mp4`** at **`1920×1080` (1080p), `24 fps`, `45.0s` (`1,080 frames`)**, H.264 High (`libx264`, `yuv420p`, BT.709 color metadata, CRF `<= 18`, `-movflags +faststart`) with synced stereo AAC audio (`44.1 kHz` or `48 kHz`, `192k`) and no text or UI in frame.
- **45.0s narrative pacing**: Pace the original four film phases smoothly across the full **45.0s** (`1,080 frames`) while keeping `c = 5 m/s` physically exact so all **nine 5-second segments** (`0–5s`, `5–10s`, …, `40–45s`) deliver rich, distinct visual progression and continuous visible motion across **`2.5s–43.75s`**:
  - Keep the opening moonlit street well-exposed and readable (cool silver-blue moonlight across wet cobbles, puddles, façades, drifting mist, cat, moths, dripping gutters, and the third-floor window silhouette) with continuous gentle camera drift from frame 0, so early frames (`2.5s` / `3.75s`) are never pitch-black or static; let the bare bulb ignite after its exact `|lamp→camera| / c` delay and send the growing ellipsoid across the mist, wet façade, cobbles, bottle shop, ivy, café bar mirror, and delayed puddles; stagger the old street lamp and neon café sign through the middle of the film so their glowing fronts visibly cross and overlap during the slow crane-up; and let the switch-off darkness ellipsoid chase the light out of the lane with distant puddle reflections lingering last before fading to black **only over the final `~0.6s` (`44.4s–45.0s`)**.
- **Audio continuity**: Generate reproducible (seeded) stereo audio (`44.1 kHz` or `48 kHz` WAV muxed as stereo AAC into `out/final.mp4`) derived from the exact same event timing code and real sound speed (`343 m/s` vs `5 m/s` light). Target approximately `−16 LUFS` integrated loudness, true peak `<= −1 dBTP`, `< 1%` clipping, and maintain continuous non-silent acoustic presence (`> −54 dBFS` RMS) across **every 5-second window** of the 45.0s film, fading to silence only over the final `~0.6s`.

### Quality-First Craft & Production QA (Unconstrained Tokens)
- **Quality-first, zero code-size or token limits**: There are no line-count, file-count, or token-count caps. Prioritize cinema-grade visual fidelity, exact ellipsoidal light-travel optics, wet-street materials and specular depth, rich architectural and street-prop storytelling, atmospheric cinematography, and nuanced sound design.
- **Production workflow & automated QA (modeled on `tide-film` & `hk-1945-2026`)**:
  - **Shared conventions & stateless evaluation**: Lock shared world coordinates, global frame clock (`t = f / 24.0`), fixed random seeds, and strictly **stateless per-frame evaluation** (`renderAt(t)` depends only on `t` and read-only precomputed simulation caches, never wall-clock time or render order) so parallel shards and re-renders are bit-identical.
  - **Gated preview → lookdev → final iteration**: Verify the pipeline on a quick proof-of-life render, then iterate on fast low-resolution and/or sparse-frame contact-sheet previews spanning all 9 five-second segments (plus 1:1 close-up crops on key fronts, reflections, and dark-tone dithering) before launching the full `1,080`-frame `1920×1080` render. Critique harshly: verify the light front is a true lamp-and-camera focus ellipsoid (not a flat scan-line), reflections/shadows/switch-off delays obey `c = 5 m/s`, and eliminate flat lighting, z-fighting, holes, aliasing, flicker, floating objects, or dead static areas.
  - **Automated preflight & visual review**: Verify `out/final.mp4` with `ffprobe` (exact `1920×1080`, `24 fps`, `45.0s` / `1,080` frames, `h264`/`yuv420p`, stereo AAC) and an automated preflight script rejecting black/blank frames (`mean luma < 2.5`), exact-duplicate frozen frames, abrupt single-frame flicker/pops, or silent 5-second audio windows (`<= −54 dBFS`) / clipping (`ffmpeg ebur128`). Extract and visually inspect keyframes from across the entire 45.0s timeline (start, every 5-second segment, and end) before finishing.

### Offline rendering

Use local installations of Node.js, three, playwright-core, Chromium with WebGL, Python with NumPy, and FFmpeg. Configure their locations with `NODE_PATH`, `THREE_DIR`, `CHROMIUM_EXEC` and `PY` as needed. Render the 1,080 frames in order or in disjoint batches, then assemble the synchronized film. Use local assets and dependencies.
