# code2video-nano

打开 [离线浏览器](index.html) 可按作品和渲染方式查看 23 组对比、46 个版本的源码与创作要求。[版本索引](sources.csv) 列出每个版本的入口和主要场景文件，[文件清单](files.csv) 列出包内的作品文件。组号沿用展示页顺序。

## 本地渲染

每组包含 `no-skill/` 和 `with-skill/`。两者分别对应基线和使用 Nano Skills 的版本。进入相应目录后，入口为 `bash render.sh`。部分作品需要可用的 GPU、EGL 或完整的 Blender、Node.js、Chromium 环境。各版本所需的 Python 包在脚本和创作要求中列出。

工具从本机安装位置读取。使用系统 PATH 提供 FFmpeg、FFprobe 和 Python。标有 `PY`、`BLENDER`、`NODE_PATH`、`THREE_DIR` 或 `CHROMIUM_EXEC` 的脚本支持设置相应的解释器、包目录或可执行文件。需要集群资源时，在自己分配的计算环境中启动渲染脚本。

分享版保留作品、媒体规格和创作要求，归档来源、实验账户、作业及会话记录已移除。代码经过静态检查，完整渲染未验证。

| 作品 | 渲染方式 | 展示页组号 |
|---|---|---|
| [Wandering Earth Elevator](wandering-earth-elevator/) | Blender Cycles | 01 |
| [Alpine River Flyover](alpine-river-flyover/) | ModernGL + GLSL | 02 |
| [Slow Light in a Rainy Alley](slow-light-in-a-rainy-alley/) | Three.js WebGL | 03 |
| [Neon City](neon-city/) | ModernGL + GLSL | 04 |
| [Samurai Storm](samurai-storm/) | Three.js + WebGL | 05 |
| [Mech Arena](mech-arena/) | ModernGL + GLSL | 06 |
| [Clockwork](clockwork/) | ModernGL + GLSL | 07 |
| [Celestial Brass Orrery](celestial-brass-orrery/) | Pure C++17 Raytracer | 08 |
| [Dyson Sphere](dyson-sphere/) | Three.js + WebGL | 09 |
| [Black Hole Horizon](black-hole-horizon/) | Three.js + WebGL | 10 |
| [Clockwork Ocean](clockwork-ocean/) | Three.js + WebGL | 11 |
| [Abyssal Bloom](abyssal-bloom/) | ModernGL + GLSL | 12、13 |
| [Golden Pendulum Hall](golden-pendulum-hall/) | Three.js + WebGL | 14 |
| [Lantern Pavilion](lantern-pavilion/) | Blender 4.3 Cycles | 15 |
| [Cyber Harbor Bridge](cyber-harbor-bridge/) | Three.js + WebGL | 16、17 |
| [Glass & Gravity](glass-and-gravity/) | Pure C++17 Raytracer | 18 |
| [Three Horizons](three-horizons/) | ModernGL + GLSL | 19 |
| [Concorde Chasing the Sun](concorde-chasing-the-sun/) | Blender Cycles | 20 |
| [Lighthouse Storm](lighthouse-storm/) | ModernGL + GLSL | 21 |
| [Quantum Bloom](quantum-bloom/) | Three.js + WebGL | 22 |
| [Frozen Colossus](frozen-colossus/) | Three.js + WebGL | 23 |
