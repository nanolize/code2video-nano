#version 330
// Rasterises stroke-font line segments (pixel coords) into a coverage mask on the GPU.
uniform vec4  uSeg[384];
uniform int   uCount;
uniform float uHalfW;
uniform vec4  uBox;      // xmin, ymin, xmax, ymax (pixels)
uniform vec3  uChan;
out vec4 fragColor;
void main(){
    vec2 p = gl_FragCoord.xy;
    if(p.x < uBox.x || p.y < uBox.y || p.x > uBox.z || p.y > uBox.w){ fragColor = vec4(0.0); return; }
    float d = 1e9;
    for(int i=0;i<uCount;i++){
        vec2 a = uSeg[i].xy, b = uSeg[i].zw;
        vec2 pa = p-a, ba = b-a;
        float h = clamp(dot(pa,ba)/max(dot(ba,ba), 1e-6), 0.0, 1.0);
        d = min(d, length(pa-ba*h));
    }
    float cov = clamp(uHalfW + 0.5 - d, 0.0, 1.0);
    fragColor = vec4(uChan*cov, cov);
}
