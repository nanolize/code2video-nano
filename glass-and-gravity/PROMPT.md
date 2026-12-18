# Project Brief: "Glass & Gravity" — Pure C++17 Native Procedural Raytracer & Audio Synthesis Film

Build a standalone, deterministic, 100% procedural **C++17 native software-rendered** short film in the current working directory (`g++ -O3 -fopenmp`), piping raw RGB frames and synthesized stereo WAV audio directly into `ffmpeg`.

## Visual & Scene Specification (12.0 seconds, 1280×720, 24 fps = 288 frames)
Write a fast multi-threaded C++17 procedural raytracing/SDF engine (`-O3 -fopenmp`) with physically-inspired reflections, soft shadows, glossy checker/marble surfaces, atmospheric gradient skies, ACES filmic tone mapping, and crisp procedural bitmap HUD titles across **3 distinct 4-second scenes** (`96 frames` each):

1. **Scene 1 (`0.0s – 4.0s`) — "Orbital Pendulum" (Reflective Chrome & Glass Spheres)**:
   - A sunlit gallery floor of alternating obsidian and alabaster tiles beneath an arcing harmonic array of mirror-chrome and refractive-tinted glass spheres swinging in phase-shifted waves, casting crisp soft shadows and bright specular caustics onto the glossy floor.
2. **Scene 2 (`4.0s – 8.0s`) — "Crystalline Lattice" (Raymarched Infinite Geometric Vault)**:
   - Smooth transition into a sweeping camera flythrough of a glowing amber-and-cobalt periodic geometric lattice (signed-distance folded architectural arches & floating emissive monoliths) with depth-fog scattering, Fresnel rim lighting, and subtle camera roll.
3. **Scene 3 (`8.0s – 12.0s`) — "Solar Eclipse" (Planetary Ring & Corona)**:
   - Pull-back into deep space framing a procedurally textured banded planet with translucent multi-band rings, orbiting glowing moons, a luminous golden solar corona rising behind the planet's limb, and a gentle fade to black over the final `0.6s`.

## Audio Specification
- Synthesize a synced stereo `44.1 kHz` 16-bit PCM WAV soundtrack directly in **C++** (zero external audio tools/assets — resonant bell-like FM harmonics in Scene 1, deep pulsing modular synth chord in Scene 2, soaring cinematic fifths pad resolving cleanly in Scene 3) and mux with the rendered video into `out/final.mp4` as AAC stereo audio.

## Rendering requirements

Use a C++17 compiler with OpenMP, plus FFmpeg and FFprobe.

- Deliverable entrypoint: executable `bash render.sh` at repo root that compiles the C++ source into `build/` (or temporary dir), runs the renderer + audio generator, and deterministically produces `out/final.mp4` (`1280×720`, `24 fps`, `12.0s`, `yuv420p` H.264 + stereo AAC).
- Pure C++17 + Bash + `ffmpeg` (zero third-party C++ dependencies, zero external downloads, zero pre-baked assets, zero generative AI).
- Before finishing, run `bash render.sh` to verify compilation + rendering succeeds cleanly, inspect `ffprobe` metadata, and confirm all 3 scenes render non-blank, distinct, animated frames.
