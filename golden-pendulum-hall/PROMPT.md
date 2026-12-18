# Project Brief: "Golden Pendulum Hall" — Three.js + Headless Chromium Procedural Kinetic Sculpture Museum Film

Build a standalone, deterministic, 100% procedural 3D architectural & kinetic-art short film in the current working directory using **Three.js + Headless Chromium (Playwright WebGL)** rendered into an MP4 video with synced procedural audio.

## Visual & Act Specification (12.0 seconds, 1280×720, 24 fps = 288 frames)
Create a grand minimalist contemporary **Kinetic Sculpture Hall** — featuring an expansive dark obsidian mirror-reflective museum floor, tall fluted charcoal gallery columns, dramatic angled volumetric-style spotlight cones descending from a coffered ceiling, and a monumental suspended **golden harmonic pendulum wave array** (24+ gleaming metallic gold & ivory spheres suspended on fine vertical cables swinging with progressively phase-shifted frequencies to form hypnotic traveling sine waves, double helices, and synchronized alignments), flanked by rotating brass kinetic ring sculptures — filmed across **3 visually distinct 4-second acts** (`96 frames` each):

1. **Act 1 (`0.0s – 4.0s`) — "Gallery Entrance" (Low Symmetrical Dolly)**:
   - Smooth axial dolly gliding low over the glossy mirror-reflective hall floor down the central nave as the golden pendulum array initiates a traveling wave beneath diagonal spotlight beams, with crisp floor reflections and an opening lower-third title (`GOLDEN PENDULUM HALL — Procedural Three.js`).
2. **Act 2 (`4.0s – 8.0s`) — "Harmonic Wave" (Side-Angle Sweeping Track)**:
   - Mid-height sweeping side tracking shot framing the pendulum spheres splitting into interlocking double-helix and counter-phase waves while dramatic spotlight shafts sweep across the metallic spheres and rotating side ring sculptures.
3. **Act 3 (`8.0s – 12.0s`) — "Grand Convergence" (Elevated Diagonal Pull-Back)**:
   - Elevated crane arc pulling back diagonally across the entire illuminated hall as the pendulums converge into a unified glowing golden wave arc and the volumetric spotlights flare softly against the dark mirror floor, fading smoothly to black over the final `0.6s`.

## Audio Specification
- Synthesize a synced stereo `44.1 kHz` procedural minimal bell-pulse soundtrack (using Node.js or Python NumPy — warm minimalist hall reverb pad with phase-locked metallic marimba/bell pulses synced to the pendulum wave cycle in Acts 1–2, building into a resonant golden harmonic chord convergence in Act 3) and mux into `out/final.mp4` as AAC stereo audio.

## Rendering requirements

Use Node.js with three and playwright-core, a headless Chromium executable, Python with NumPy, SciPy and Pillow, plus FFmpeg and FFprobe. Select the local installations with `NODE_PATH`, `THREE_DIR`, `CHROMIUM_EXEC` and `PY` as needed.

- Deliverable entrypoint: executable `bash render.sh` at repo root that deterministically produces `out/final.mp4` (`1280×720`, `24 fps`, `12.0s`, `yuv420p` H.264 + stereo AAC).
- Zero external downloads, zero pre-baked assets, zero generative AI.
- Before finishing, run `bash render.sh` to verify it succeeds cleanly, inspect `ffprobe` metadata, and confirm all 3 acts render non-blank, distinct, animated frames.
