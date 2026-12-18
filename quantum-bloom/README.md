# Quantum Bloom

1920 × 1080 · 60 fps · 24 s

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used GPT-6.3 Astra (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#quantum-bloom).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 25,139 | 13,828 | 44.99% |
| Session tokens | 6,713,248 | 1,187,875 | 82.31% |
| Cost (USD) | $5.32 (estimated) | $2.02 (estimated) | 62.04% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 22 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
