# Project Brief: "Cyber Harbor Bridge" — Three.js + Headless Chromium Procedural Nocturnal City Film

Build a standalone, deterministic, 100% procedural 3D architectural & light-show short film in the current working directory using **Three.js + Headless Chromium (Playwright WebGL)** rendered into an MP4 video with synced procedural audio.

## Visual & Act Specification (12.0 seconds, 1280×720, 24 fps = 288 frames)
Create a sleek nocturnal **Cyber Harbor Bridge** — a monumental illuminated cable-stayed suspension bridge spanning a rain-swept dark harbor, featuring towering twin steel pylons lined with glowing cyan/magenta neon strips, taut suspension cables, streaking light-trail vehicles along the deck, rain streaks with reflective water ripples, a distant glowing skyline, and a synchronized **autonomous aerial drone light-show** forming shifting 3D geometric constellations above the span — filmed across **3 visually distinct 4-second acts** (`96 frames` each):

1. **Act 1 (`0.0s – 4.0s`) — "Harbor Approach" (Low Rain-Swept Dolly)**:
   - Low sweeping approach skimming across the dark reflective harbor water through falling rain toward the towering neon-lit suspension bridge pylons and glowing deck traffic, with moody fog and an opening lower-third title (`CYBER HARBOR BRIDGE — Procedural Three.js`).
2. **Act 2 (`4.0s – 8.0s`) — "Deck & Cables" (High-Speed Tracking Run)**:
   - Dynamic tracking shot gliding along the bridge roadway past glowing cable stays, pulsing pylon light bands, and neon light-trail vehicles as swarms of luminous drones ascend above the cables.
3. **Act 3 (`8.0s – 12.0s`) — "Drone Constellation" (Elevated Harbor Panorama)**:
   - Sweeping elevated pull-back orbit showcasing the full illuminated bridge span reflected in the harbor while hundreds of synchronized glowing drones morph into a radiant pulsing geometric ring & diamond formation in the night sky, fading smoothly to black over the final `0.6s`.

## Audio Specification
- Synthesize a synced stereo `44.1 kHz` procedural synthwave stereo soundtrack (using Node.js or Python NumPy — dark rain ambience and warm analog bass pulse in Act 1, driving arpeggiated synthwave lead and rhythmic snare/hi-hat pulse in Act 2, wide triumphant neon pad chords and shimmering drone chimes in Act 3) and mux into `out/final.mp4` as AAC stereo audio.

## Rendering requirements

Use Node.js with three and playwright-core, a headless Chromium executable, Python with NumPy, SciPy and Pillow, plus FFmpeg and FFprobe. Select the local installations with `NODE_PATH`, `THREE_DIR`, `CHROMIUM_EXEC` and `PY` as needed.

- Deliverable entrypoint: executable `bash render.sh` at repo root that deterministically produces `out/final.mp4` (`1280×720`, `24 fps`, `12.0s`, `yuv420p` H.264 + stereo AAC).
- Zero external downloads, zero pre-baked assets, zero generative AI.
- Before finishing, run `bash render.sh` to verify it succeeds cleanly, inspect `ffprobe` metadata, and confirm all 3 acts render non-blank, distinct, animated frames.
