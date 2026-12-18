out vec2 pixel;
float hash(ivec2 p) {
    uvec2 q=uvec2(p)&1023u;
    uint x=q.x+q.y*1024u;
    x^=x>>16; x*=0x7feb352du; x^=x>>15; x*=0x846ca68bu; x^=x>>16;
    return float(x)/4294967296.;
}
void main(){
    ivec2 p=ivec2(gl_FragCoord.xy);
    pixel=vec2(hash(p),hash(p+ivec2(37,239)));
}
