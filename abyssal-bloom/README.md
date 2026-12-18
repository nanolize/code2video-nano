# Abyssal Bloom

ModernGL + GLSL

[Creative brief](PROMPT.md)

## Nano Skills results

### Variant A · GPT-6.3 Astra (xhigh)

Both runs used the same brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#abyssal-bloom-astra).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 17,233 | 8,696 | 49.54% |
| Session tokens | 2,175,854 | 390,498 | 82.05% |
| Cost (USD) | $2.32 (estimated) | $0.91 (estimated) | 60.66% |

### Variant B · Claude Fable 5.2 (xhigh)

Both runs used the same brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#abyssal-bloom-fable).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 26,454 | 4,877 | 81.56% |
| Session tokens | 1,181,218 | 632,289 | 46.47% |
| Cost (USD) | $7.27 (estimated) | $4.92 | 32.22% |

## Render locally

| Showcase comparison | Variant | Baseline | With Nano Skills |
|---|---|---|---|
| 12 | A | [Render script](variant-a/no-skill/render.sh) | [Render script](variant-a/with-skill/render.sh) |
| 13 | B | [Render script](variant-b/no-skill/render.sh) | [Render script](variant-b/with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
