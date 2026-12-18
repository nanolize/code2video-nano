# Project Brief: "Lantern Pavilion" — Multi-Shot Blender 4.3 Cycles Procedural Architectural Short

Build a standalone, 100% procedural 3D architectural short film in the current working directory using **Blender 4.3.2 (`--background --python`)** with Cycles GPU rendering.

## Visual & Shot Specification (9.0 seconds, 1280×720, 24 fps = 216 frames)
Build a cohesive procedural lakeside architectural scene — a minimalist timber-and-stone **Lantern Pavilion** resting on a stepped stone plinth over a reflective pond, featuring fluted columns, a tiered cantilevered timber roof with eaves, warm glowing hanging paper lanterns, stepping stones, and low minimalist surrounding hills — filmed across **3 distinct cinematic shots** (`3.0s` / `72 frames` each):

1. **Shot 1 (`0.0s – 3.0s`) — Golden Approach (Wide Dolly)**:
   - Smooth wide dolly moving across the reflective water basin toward the pavilion facade under warm late-afternoon sunlight, with crisp reflections of the columns and glowing warm lanterns in the water.
2. **Shot 2 (`3.0s – 6.0s`) — Colonnade Passage (Low-Angle Interior Tracking)**:
   - Low-angle tracking camera gliding down the pavilion colonnade, framing repeating fluted pillars, timber roof beams overhead, warm emissive lanterns gently swaying, and long diagonal golden shadows across the stone deck.
3. **Shot 3 (`6.0s – 9.0s`) — Twilight Reflection (Elevated Orbit & Closing)**:
   - Elevated arc camera orbiting the pavilion as the sky transitions into deep twilight blue and the warm interior lanterns brighten against the dusk water reflections, ending with a gentle fade to black over the final `0.5s`.

## Audio Specification
- Synthesize a synced stereo `44.1 kHz` procedural ambient architectural score (pure Python/NumPy/SciPy — gentle water ambience, resonant wooden/pentatonic plucked bell notes, warm pad swell resolving at twilight) and mux into `out/final.mp4` as AAC stereo audio.

## Rendering requirements

Use Blender with Cycles, Python with NumPy, SciPy and Pillow, plus FFmpeg and FFprobe. Set `BLENDER` and `PY` when these programs are outside PATH. Use a compatible GPU and enable denoising.

- Deliverable entrypoint: executable `bash render.sh` at repo root that produces `out/final.mp4` (`1280×720`, `24 fps`, `9.0s`, `yuv420p` H.264 + stereo AAC).
- Zero external downloads, zero `.blend` files downloaded from outside, zero generative AI.
- Before finishing, run `bash render.sh` to verify it succeeds cleanly, inspect `ffprobe` metadata, and confirm all 3 shots render non-blank, distinct frames cleanly.
