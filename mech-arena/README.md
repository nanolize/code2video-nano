# Mech Arena

ModernGL + GLSL

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used Claude Fable 5.2 (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#mech-arena).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 117,100 | 28,300 | 75.9% |
| Session tokens | 30,660,000 | 21,310,000 | 30.5% |
| Cost (USD) | $58.63 | $27.60 | 52.93% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 06 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
