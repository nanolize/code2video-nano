# code2video-nano

This repository contains the rendering source code and creative briefs for 21 video projects. Each of the 23 comparisons pairs a baseline version (`no-skill/`) with a version created using Nano Skills (`with-skill/`), for a total of 46 versions. Abyssal Bloom and Cyber Harbor Bridge each have two comparison pairs, grouped under `variant-a/` and `variant-b/`.

## Browse the source

After downloading the repository, open the [offline source browser](index.html) to read the briefs and compare the code. The [version index](sources.csv) lists the entry script and main scene file for each version. The [file inventory](files.csv) lists the files by project. The comparison numbers below follow the order on the showcase page.

## Render locally

Open a project's `PROMPT.md` for its creative brief and check the version's `render.sh` for dependencies. From the repository root, you can render the baseline version of Lantern Pavilion as follows.

```bash
cd lantern-pavilion/no-skill
bash render.sh
```

Use `with-skill/` to render the Nano Skills version. Make FFmpeg, FFprobe, and Python available on `PATH` as needed. Depending on the renderer, you may also need a GPU with EGL support, Blender, or Node.js and Chromium. Scripts that use `PY`, `BLENDER`, `NODE_PATH`, `THREE_DIR`, or `CHROMIUM_EXEC` accept local tool or package paths through those variables. On a compute cluster, run the script within your own allocation.

### On macOS

The render scripts target Linux with an NVIDIA GPU. On a Mac, start any version from the repository root with `render-macos.sh`.

```bash
brew install ffmpeg node libomp cairo
bash render-macos.sh lantern-pavilion/with-skill
```

The script renders an adapted copy with Metal and leaves the published sources untouched. The first run downloads Python packages, three.js and fonts to `~/Library/Caches/code2video-nano`. Three.js projects need Google Chrome or Chromium. Blender projects need Blender 4.5 LTS. Alpine River Flyover needs OpenGL 4.3, which macOS does not provide.

## Comparison scope

The public briefs are edited for readability. Longer briefs condense production instructions and retain creative direction, timing, media specifications and quality criteria. They describe targets. The release passed static source checks, and full renders were not independently verified for this release.

Each pair uses the same model and brief. The [comparison page](https://nanolize.github.io/nanolize-code2video-page/#comparison-method) lists model settings and measurement conventions. The project tables preserve the published code size, session tokens, costs and estimate labels.

## Projects

| Project | Renderer | Comparison |
|---|---|---|
| [Wandering Earth Elevator](wandering-earth-elevator/) | Blender Cycles | 01 |
| [Alpine River Flyover](alpine-river-flyover/) | ModernGL + GLSL | 02 |
| [Slow Light in a Rainy Alley](slow-light-in-a-rainy-alley/) | Three.js + WebGL | 03 |
| [Neon City](neon-city/) | ModernGL + GLSL | 04 |
| [Samurai Storm](samurai-storm/) | Three.js + WebGL | 05 |
| [Mech Arena](mech-arena/) | ModernGL + GLSL | 06 |
| [Clockwork](clockwork/) | ModernGL + GLSL | 07 |
| [Celestial Brass Orrery](celestial-brass-orrery/) | C++17 ray tracer | 08 |
| [Dyson Sphere](dyson-sphere/) | Three.js + WebGL | 09 |
| [Black Hole Horizon](black-hole-horizon/) | Three.js + WebGL | 10 |
| [Clockwork Ocean](clockwork-ocean/) | Three.js + WebGL | 11 |
| [Abyssal Bloom](abyssal-bloom/) | ModernGL + GLSL | 12, 13 |
| [Golden Pendulum Hall](golden-pendulum-hall/) | Three.js + WebGL | 14 |
| [Lantern Pavilion](lantern-pavilion/) | Blender 4.3 Cycles | 15 |
| [Cyber Harbor Bridge](cyber-harbor-bridge/) | Three.js + WebGL | 16, 17 |
| [Glass & Gravity](glass-and-gravity/) | C++17 ray tracer | 18 |
| [Three Horizons](three-horizons/) | ModernGL + GLSL | 19 |
| [Concorde Chasing the Sun](concorde-chasing-the-sun/) | Blender Cycles | 20 |
| [Lighthouse Storm](lighthouse-storm/) | ModernGL + GLSL | 21 |
| [Quantum Bloom](quantum-bloom/) | Three.js + WebGL | 22 |
| [Frozen Colossus](frozen-colossus/) | Three.js + WebGL | 23 |
