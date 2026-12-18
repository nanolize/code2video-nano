layout(location=0) in vec3 cube;
layout(location=1) in vec4 origin;
layout(location=2) in vec4 shape;
layout(location=3) in vec4 tint;
flat out vec4 O,S,C;
void main(){
    O=origin; S=shape; C=tint;
#ifdef MEDUSA
    vec3 box=vec3(1.43,1.26,1.43);
    gl_Position=project(centerJ(O,S)+cube*box*O.w);
#else
    gl_Position=project(O.xyz+cube*S.xyz*1.36);
#endif
}
