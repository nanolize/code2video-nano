# Alpine River Flyover

ModernGL + GLSL

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used GPT-6.3 Astra (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#alpine-river-flyover).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 85,700 | 9,979 | 88.4% |
| Session tokens | 37,660,000 | 9,820,000 | 73.92% |
| Cost (USD) | $20.87 (estimated) | $6.53 (estimated) | 68.71% |

This brief was used to develop Nano Skills, so the reductions may be larger than on new briefs.

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 02 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
