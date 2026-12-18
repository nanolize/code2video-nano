uniform sampler2D bark;
in vec3 st;
in vec3 rel;
flat in vec3 tint;
out vec4 leaf;
void main(){
    vec2 a=texture(bark,vec2((st.z+st.x)*.25,st.y)).rg;
    if(a.g<.253)discard;
    float h=st.y;
    float l=a.r/max(.22,a.g);
    float bright=(.36+.8*h)*(.53+.9*tint.x)*l;
    float sunlit=mix(tint.y,.87,ss(.41,.96,h))*(.31+.69*sat(1.-st.x*1.41));
    leaf=vec4(bright,sunlit,tint.z,length(rel));
}
