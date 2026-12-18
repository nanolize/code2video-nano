# Frozen Colossus

1920 × 1080 · 60 fps · 24 s

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used GPT-6.3 Astra (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#frozen-colossus).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 25,810 | 16,118 | 37.55% |
| Session tokens | 5,461,735 | 1,094,330 | 79.96% |
| Cost (USD) | $4.65 (estimated) | $1.90 (estimated) | 59.28% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 23 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
