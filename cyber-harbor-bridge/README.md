# Cyber Harbor Bridge

Three.js + WebGL

[Creative brief](PROMPT.md)

## Nano Skills results

### Variant A · GPT-6.3 Astra (xhigh)

Both runs used the same brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#cyber-harbor-bridge-astra).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 14,890 | 9,114 | 38.79% |
| Session tokens | 2,286,954 | 519,364 | 77.29% |
| Cost (USD) | $2.14 (estimated) | $0.92 (estimated) | 57% |

### Variant B · Claude Fable 5.2 (xhigh)

Both runs used the same brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#cyber-harbor-bridge-fable).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 35,769 | 5,865 | 83.6% |
| Session tokens | 4,509,908 | 648,051 | 85.63% |
| Cost (USD) | $11.33 (estimated) | $2.94 | 74.05% |

## Render locally

| Showcase comparison | Variant | Baseline | With Nano Skills |
|---|---|---|---|
| 16 | A | [Render script](variant-a/no-skill/render.sh) | [Render script](variant-a/with-skill/render.sh) |
| 17 | B | [Render script](variant-b/no-skill/render.sh) | [Render script](variant-b/with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
