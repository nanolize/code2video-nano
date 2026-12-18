# Neon City

ModernGL + GLSL

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used Claude Fable 5.2 (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#neon-city).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 65,500 | 17,000 | 74% |
| Session tokens | 14,760,000 | 14,620,000 | 0.95% |
| Cost (USD) | $28.24 | $23.87 | 15.47% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 04 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
