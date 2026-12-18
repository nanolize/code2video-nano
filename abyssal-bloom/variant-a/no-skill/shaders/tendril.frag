in vec4 dye;
in vec3 coord,world;
out vec4 color;
void main(){
    float y=coord.x, v=abs(coord.y);
    float u=coord.z;
    float wave=.5+.5*cos(8.3*y-t*4.6);
    float k=dye.w>.5 ? (.105+.41*pow(v,4.))*(.78+.42*wave):
            (.81+1.67*pow(wave,9.))*(1.-v*v);
    float d=length(world-eye);
    vec3 tr=absorb(d);
    float end=1.-smoothstep(.61,1.,u);
    vec3 light=tr*tr*(dye.rgb+.054)*k*end;
    if(act==2)light*=.49;
    color=vec4(light,(act==2?.57:.068+.15*k)*end);
}
