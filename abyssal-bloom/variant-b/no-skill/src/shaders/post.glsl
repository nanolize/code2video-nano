#version 330
// Final composite: bloom + ACES filmic tone map + vignette + grain + lower-third titles + fades
uniform sampler2D uScene, uBloomA, uBloomB, uBloomC, uTitle;
uniform vec2  uRes;
uniform float uTime, uFade, uFrame;
uniform vec3  uTitleAlpha;   // per-act title opacity
uniform vec3  uAccent;       // title accent colour
out vec4 fragColor;

vec3 aces(vec3 c){
    // ACES RRT+ODT fit (sRGB -> ACEScg-ish -> fit -> sRGB)
    const mat3 mi = mat3(0.59719, 0.07600, 0.02840,  0.35458, 0.90834, 0.13383,  0.04823, 0.01566, 0.83777);
    const mat3 mo = mat3(1.60475,-0.10208,-0.00327, -0.53108, 1.10813,-0.07276, -0.07367,-0.00605, 1.07602);
    vec3 v = mi*c;
    vec3 a = v*(v+0.0245786) - 0.000090537;
    vec3 b = v*(0.983729*v+0.4329510) + 0.238081;
    return clamp(mo*(a/b), 0.0, 1.0);
}
float h12(vec2 p){ vec3 q = fract(vec3(p.xyx)*0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x+q.y)*q.z); }

void main(){
    vec2 px = gl_FragCoord.xy;
    vec2 uv = px/uRes;
    vec2 cc = uv - 0.5;
    // subtle chromatic fringe toward the corners (wet-lens feel)
    vec2 off = cc*dot(cc,cc)*0.012;
    vec3 hdr = vec3(texture(uScene, uv+off).r, texture(uScene, uv).g, texture(uScene, uv-off).b);
    vec3 bloom = 0.42*texture(uBloomA, uv).rgb + 0.34*texture(uBloomB, uv).rgb + 0.30*texture(uBloomC, uv).rgb;
    vec3 col = hdr + bloom*0.55;
    col *= 1.0 - 0.38*smoothstep(0.25, 0.95, length(cc*vec2(1.0, 0.82))*1.25);   // vignette
    col = aces(col*1.05);
    col = pow(col, vec3(1.0/2.2));

    // ---- lower-third titles (pre-rasterised on GPU from a stroke-font SDF) ----
    vec2 tuv = vec2(uv.x, uv.y);
    vec3 tm = texture(uTitle, tuv).rgb;
    vec3 ts = texture(uTitle, tuv + vec2(-2.0, 2.0)/uRes).rgb;
    float cov = dot(tm, uTitleAlpha), sh = dot(ts, uTitleAlpha);
    float alphaT = max(uTitleAlpha.x, max(uTitleAlpha.y, uTitleAlpha.z));
    float scrim = alphaT*smoothstep(0.34, 0.0, uv.y)*smoothstep(0.75, 0.15, uv.x)*0.55;
    col *= 1.0 - scrim;
    col *= 1.0 - 0.6*sh;
    // accent rule between title and subtitle, wipes in with the title
    float rule = step(abs(px.y - 104.5), 1.0) * step(72.0, px.x) * step(px.x, 72.0 + 330.0*alphaT);
    col = mix(col, uAccent, rule*alphaT*0.9);
    col = mix(col, vec3(0.97, 0.99, 1.0), clamp(cov, 0.0, 1.0));

    col *= uFade;
    col += (h12(px + uFrame*17.31) - 0.5)*(1.6/255.0)*step(0.001, uFade);    // grain / dither
    fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
