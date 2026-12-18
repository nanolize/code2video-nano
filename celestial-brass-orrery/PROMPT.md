# Project Brief: "Celestial Brass Orrery" — Pure C++17 Native Procedural Raytracer & Audio Film

Build a standalone, deterministic, 100% procedural **C++17 native software-rendered** short film in the current working directory (`g++ -O3 -fopenmp`), piping raw RGB frames and synthesized stereo WAV audio directly into `ffmpeg`.

## Visual & Act Specification (12.0 seconds, 1280×720, 24 fps = 288 frames)
Write a fast multi-threaded C++17 procedural raytracing engine (`-O3 -fopenmp`) with physically-inspired metallic brass reflections, Fresnel glass refraction, glossy tabletop caustics, soft shadows, glowing volumetric corona light, ACES filmic tone mapping, and crisp procedural bitmap HUD titles across **3 distinct 4-second acts** (`96 frames` each):

1. **Act 1 (`0.0s – 4.0s`) — "Clockwork Awakening" (Low Table-Level Orbit)**:
   - A polished dark slate & inlaid brass astronomical table holding a gleaming **clockwork celestial orrery**: concentric engraved brass orbital rings, rotating radial brass arms, interlocking gear-ring collars, and luminous amber central sun sphere surrounded by orbiting refractive crystal-glass and polished mineral planets casting glowing caustic pools onto the tabletop.
2. **Act 2 (`4.0s – 8.0s`) — "Refractive Conjunction" (Close Tracking Through the Rings)**:
   - Close sweeping camera gliding directly through the rotating brass orbital arms and refractive glass planets, highlighting bright specular highlights, rainbow-tinted Fresnel rim glints, translucent banded planetary rings, and sharp soft-shadow alignments across the brass astrolabe dial below.
3. **Act 3 (`8.0s – 12.0s`) — "Eclipse Corona" (Dramatic Syzygy Alignment & Finale)**:
   - Slow dramatic camera arc bringing a dark ringed outer planet directly across the blazing central sun sphere in a glowing celestial eclipse, igniting a radiant golden-amber corona halo and starfield backdrop while the brass rings glide smoothly into alignment, fading cleanly to black over the final `0.6s`.

## Audio Specification
- Synthesize a synced stereo `44.1 kHz` 16-bit PCM WAV soundtrack directly in **C++** (zero external audio tools/assets — delicate rhythmic clockwork escapement ticks and warm brass-bell harmonic chimes in Act 1, shimmering crystalline glass-harp harmonics in Act 2, resonant low celestial fifths drone and radiant bell chord during the eclipse in Act 3) and mux with the rendered video into `out/final.mp4` as AAC stereo audio.

## Rendering requirements

Use a C++17 compiler with OpenMP, plus FFmpeg and FFprobe.

- Deliverable entrypoint: executable `bash render.sh` at repo root that compiles the C++ source into `build/` (or temporary dir), runs the renderer + audio generator, and deterministically produces `out/final.mp4` (`1280×720`, `24 fps`, `12.0s`, `yuv420p` H.264 + stereo AAC).
- Pure C++17 + Bash + `ffmpeg` (zero third-party C++ dependencies, zero external downloads, zero pre-baked assets, zero generative AI).
- Before finishing, run `bash render.sh` to verify compilation + rendering succeeds cleanly, inspect `ffprobe` metadata, and confirm all 3 acts render non-blank, distinct, animated frames.
