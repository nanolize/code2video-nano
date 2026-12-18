# Project Brief: "Three Horizons" — Multi-Wonder ModernGL/EGL + GLSL Procedural Landscape Film

Build a standalone, deterministic, 100% GPU-rendered multi-wonder procedural landscape short film in the current working directory using **Python ModernGL (headless EGL) + GLSL fragment shaders**.

## Visual & Scene Specification (12.0 seconds, 1280×720, 24 fps = 288 frames)
Render a cinematic raymarched landscape anthology (`1280×720`, `24 fps`, `12.0 s`) featuring **3 visually distinct 4-second procedural worlds** with smooth crossfades, camera choreography, atmospheric lighting, ACES/filmic tone mapping, and crisp lower-third title overlays:

1. **Wonder 1 (`0.0s – 4.0s`) — "Redstone Canyon" (Sunset Arches & Stratified Mesas)**:
   - Low-altitude camera gliding through a sculpted stratified sandstone canyon with layered sedimentary bands, warm low-angle golden sunset sun, directional shadows, volumetric-style atmospheric haze, and glowing sky gradient.
2. **Wonder 2 (`4.0s – 8.0s`) — "Glacier Spire" (Alpine Peaks & Drifting Mist)**:
   - Sweeping aerial flyover across jagged snow-dusted granite alpine ridges with slope-dependent snow vs dark rock shading, crisp blue-gold sunlight, sunlit valley fog, and drifting procedural clouds.
3. **Wonder 3 (`8.0s – 12.0s`) — "Obsidian Shoals" (Moonlit Volcanic Sea & Bioluminescent Surf)**:
   - Camera skimming over animated multi-octave ocean waves toward towering dark basalt sea-stacks beneath a luminous moonlit twilight sky, with specular water reflections and cyan bioluminescent glow along the shoreline foam, fading cleanly to black over the final `0.6s`.

## Audio Specification
- Synthesize a synced stereo `44.1 kHz` procedural ambient/cinematic score (pure Python/NumPy/SciPy math — warm brass-like pad for Canyon, airy crystalline shimmer + wind for Glacier, deep ocean swell + harmonic chimes for Obsidian Shoals) seamlessly crossfaded across the 3 wonders and muxed into `out/final.mp4` as AAC stereo audio.

## Rendering requirements

Use a Python environment with moderngl, glcontext, NumPy, SciPy and Pillow, an EGL-compatible graphics context, FFmpeg and FFprobe. Select the Python executable with `PY`.

- Deliverable entrypoint: executable `bash render.sh` at repo root that deterministically produces `out/final.mp4` (`1280×720`, `24 fps`, `12.0s`, `yuv420p` H.264 + stereo AAC).
- Zero external downloads, zero pre-baked textures/models/audio, zero generative AI.
- Before finishing, run `bash render.sh` to verify it succeeds cleanly, inspect `ffprobe` metadata, and confirm all 3 wonders render non-blank, distinct frames cleanly on GPU.
