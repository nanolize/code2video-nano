# Lighthouse Storm

ModernGL + GLSL

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used Claude Fable 5.2 (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#lighthouse-storm).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 48,600 | 14,600 | 70% |
| Session tokens | 35,140,000 | 17,960,000 | 48.89% |
| Cost (USD) | $36.96 | $25.27 | 31.63% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 21 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
