# Clockwork

ModernGL + GLSL

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used Claude Fable 5.2 (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#clockwork).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 52,400 | 15,500 | 70.4% |
| Session tokens | 24,610,000 | 9,370,000 | 61.93% |
| Cost (USD) | $32.55 | $22.14 | 31.98% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 07 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
