# Glass & Gravity

Pure C++17 Raytracer

[Creative brief](PROMPT.md)

## Nano Skills results

Both runs used GPT-6.3 Astra (xhigh) on the same creative brief. Figures come from the [showcase comparison](https://nanolize.github.io/nanolize-code2video-page/#glass-and-gravity-astra).

| Metric | Baseline | With Nano Skills | Reduction |
|---|---:|---:|---:|
| Code size (tokens) | 13,884 | 8,875 | 36.08% |
| Session tokens | 2,003,922 | 414,195 | 79.33% |
| Cost (USD) | $2.06 (estimated) | $1.05 (estimated) | 49.03% |

## Render locally

| Showcase comparison | Baseline | With Nano Skills |
|---|---|---|
| 18 | [Render script](no-skill/render.sh) | [Render script](with-skill/render.sh) |

Run `bash render.sh` from the selected version directory. See the creative brief and render script for dependencies.
