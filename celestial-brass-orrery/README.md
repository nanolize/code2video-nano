# Celestial Brass Orrery

Pure C++17 Raytracer

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used GPT-6.3 Astra (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#celestial-brass-orrery-astra).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 14,118 | 9,046 | 35.93% |
| Session tokens | 1,805,232 | 440,734 | 75.59% |
| Cost (USD) | $1.97 (estimated) | $0.99 (estimated) | 50.09% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 08 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
