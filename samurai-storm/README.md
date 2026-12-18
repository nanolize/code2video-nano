# Samurai Storm

1920 × 1080 · 60 fps · 24 s

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used GPT-6.3 Astra (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#samurai-storm).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 25,109 | 17,420 | 30.62% |
| Session tokens | 3,675,476 | 1,565,655 | 57.4% |
| Cost (USD) | $3.58 (estimated) | $2.37 (estimated) | 33.62% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 05 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
