#version 330
// uMode 0: bright-pass downsample   1: plain downsample   2: separable gaussian blur
// uMode 3: 2x2 supersample resolve (luma-weighted so HDR highlights stay anti-aliased)
uniform sampler2D uTex;
uniform vec2 uTexel;     // 1/size of the source
uniform vec2 uDir;
uniform int  uMode;
in vec2 vUV;
out vec4 fragColor;
vec3 pre(vec3 c){
    float l = max(c.r, max(c.g, c.b));
    float k = smoothstep(0.55, 1.6, l);          // soft knee
    return c*k/(1.0 + 0.15*l);                   // tame fireflies
}
void main(){
    vec3 s = vec3(0.0);
    if(uMode == 3){
        ivec2 b = ivec2(gl_FragCoord.xy)*2;
        float wsum = 0.0;
        for(int j=0;j<2;j++) for(int i=0;i<2;i++){
            vec3 c = texelFetch(uTex, b + ivec2(i, j), 0).rgb;
            float w = 1.0/(1.0 + max(c.r, max(c.g, c.b)));
            s += c*w; wsum += w;
        }
        s /= wsum;
    } else if(uMode < 2){
        vec2 o = uTexel;
        vec3 a = texture(uTex, vUV + o*vec2(-1.0,-1.0)).rgb;
        vec3 b = texture(uTex, vUV + o*vec2( 1.0,-1.0)).rgb;
        vec3 c = texture(uTex, vUV + o*vec2(-1.0, 1.0)).rgb;
        vec3 d = texture(uTex, vUV + o*vec2( 1.0, 1.0)).rgb;
        if(uMode == 0){ a = pre(a); b = pre(b); c = pre(c); d = pre(d); }
        s = 0.25*(a+b+c+d);
    } else {
        vec2 o = uTexel*uDir;
        s  = texture(uTex, vUV).rgb*0.2270270270;
        s += (texture(uTex, vUV + o*1.3846153846).rgb + texture(uTex, vUV - o*1.3846153846).rgb)*0.3162162162;
        s += (texture(uTex, vUV + o*3.2307692308).rgb + texture(uTex, vUV - o*3.2307692308).rgb)*0.0702702703;
    }
    fragColor = vec4(s, 1.0);
}
