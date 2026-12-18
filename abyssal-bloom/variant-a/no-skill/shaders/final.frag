uniform sampler2D source,glow1,glow2,glow3,glow4,glow5;
in vec2 uv;
out vec4 color;
vec3 aces(vec3 c){return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);}
void main(){
    vec2 s=(uv-.5)*2.;
    vec3 c=texture(source,uv).rgb;
    vec3 g=texture(glow1,uv).rgb*.24+texture(glow2,uv).rgb*.26+texture(glow3,uv).rgb*.28+
           texture(glow4,uv).rgb*.29+texture(glow5,uv).rgb*.31;
    c=c*(act==0?.91:act==1?.83:.79)+g*(act==0?.16:act==1?.42:.57);
    float vig=max(.19,1.-.34*dot(s,s));
    c*=vig;
    c*=vec3(.92,1.,1.07);
    c=pow(aces(c),vec3(.47));
    color=vec4(c,1.);
}
