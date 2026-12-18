# Lantern Pavilion

Blender 4.3 Cycles

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used GPT-6.3 Astra (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#lantern-pavilion-astra).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 11,224 | 6,509 | 42.01% |
| Session tokens | 2,671,565 | 552,689 | 79.31% |
| Cost (USD) | $2.87 (estimated) | $0.90 (estimated) | 68.56% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 15 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
