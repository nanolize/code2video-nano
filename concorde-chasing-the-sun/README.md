# Concorde Chasing the Sun

Blender Cycles

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used GPT-6.3 Astra (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#concorde-chasing-the-sun).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 37,048 | 23,479 | 36.63% |
| Session tokens | 41,531,793 | 6,809,355 | 83.6% |
| Cost (USD) | $21.89 | $5.20 | 76.25% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 20 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
