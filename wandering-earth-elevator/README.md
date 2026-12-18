# Wandering Earth Elevator

Blender Cycles

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used GPT-6.3 Astra (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#wandering-earth-elevator).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 52,823 | 22,440 | 57.52% |
| Session tokens | 21,955,009 | 4,656,954 | 78.79% |
| Cost (USD) | $12.21 | $3.74 | 69.32% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 01 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
