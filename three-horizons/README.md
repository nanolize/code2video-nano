# Three Horizons

ModernGL + GLSL

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used GPT-6.3 Astra (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#three-horizons-astra).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 12,429 | 8,502 | 31.6% |
| Session tokens | 2,193,883 | 339,022 | 84.55% |
| Cost (USD) | $2.29 (estimated) | $0.99 (estimated) | 56.61% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 19 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
