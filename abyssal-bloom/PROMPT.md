# Project Brief: "Abyssal Bloom" — Multi-Act ModernGL/EGL + GLSL Raymarched Bioluminescent Reef Film

Build a standalone, deterministic, 100% GPU-rendered multi-act procedural underwater short film in the current working directory using **Python ModernGL (headless EGL) + GLSL fragment shaders**.

## Visual & Act Specification (12.0 seconds, 1280×720, 24 fps = 288 frames)
Render a cinematic raymarched deep-sea bioluminescent short film (`1280×720`, `24 fps`, `12.0 s`) featuring **3 visually distinct 4-second acts** (`96 frames` each) with smooth crossfades, buoyant underwater camera choreography, volumetric god-rays, subsurface bioluminescence, suspended plankton motes, ACES filmic tone mapping, and crisp lower-third title overlays:

1. **Act 1 (`0.0s – 4.0s`) — "Sunlit Coral Canyon" (Volumetric Descent)**:
   - Camera gliding down into a sculpted tiered reef canyon draped in procedural brain coral, sea-fan ridges, and anemone domes as animated shimmering volumetric god-rays and dancing caustics filter down from the rippled ocean surface above.
2. **Act 2 (`4.0s – 8.0s`) — "Jellyfish Bloom" (Bioluminescent Drift)**:
   - Tracking shot weaving through a buoyant bloom of translucent pulsing bioluminescent jellyfish with undulating bell domes and trailing glowing cyan, magenta, and electric-gold tentacles drifting through deep cobalt twilight waters filled with sparkling plankton particles.
3. **Act 3 (`8.0s – 12.0s`) — "Abyssal Cathedral" (Deep Reef Glow & Finale)**:
   - Wide ascending orbit pulling back over the dark abyssal reef floor illuminated by pulsing turquoise coral vents, glowing kelp spires, and ascending jellyfish silhouettes silhouetted against turquoise surface rays, fading cleanly to black over the final `0.6s`.

## Audio Specification
- Synthesize a synced stereo `44.1 kHz` procedural underwater ambient soundtrack (pure Python/NumPy/SciPy math — warm low-pass filtered ocean current swell and shimmering caustic synth pads in Act 1, delicate glassy water-harp pulses and ethereal whale-like harmonic glides in Act 2, deep resonant abyssal chord swell resolving gently in Act 3) seamlessly crossfaded across the 3 acts and muxed into `out/final.mp4` as AAC stereo audio.

## Rendering requirements

Use a Python environment with moderngl, glcontext, NumPy, SciPy and Pillow, an EGL-compatible graphics context, FFmpeg and FFprobe. Select the Python executable with `PY`.

- Deliverable entrypoint: executable `bash render.sh` at repo root that deterministically produces `out/final.mp4` (`1280×720`, `24 fps`, `12.0s`, `yuv420p` H.264 + stereo AAC).
- Zero external downloads, zero pre-baked textures/models/audio, zero generative AI.
- Before finishing, run `bash render.sh` to verify it succeeds cleanly, inspect `ffprobe` metadata, and confirm all 3 acts render non-blank, distinct, animated frames cleanly on GPU.
