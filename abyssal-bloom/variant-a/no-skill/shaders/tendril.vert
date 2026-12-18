layout(location=0) in vec4 origin;
layout(location=1) in vec4 shape;
layout(location=2) in vec4 tint;
uniform int strands;
out vec4 dye;
out vec3 coord;
out vec3 world;
void main(){
    int i=gl_InstanceID%strands;
    float u=float(gl_VertexID/2)/104., v=float((gl_VertexID%2)*2-1);
    float id=float(i)+shape.x*170.;
    bool sail=i<6;
    float phi=sail?float(i)*1.0472:float(i-6)*TAU/float(strands-6);
    float a=phase(shape);
    float len=sail?1.56+hash(id)*1.14:1.71+hash(id)*2.52;
    float y=u*len;
    float psi=phi+.36*y;
    float dist=sail?.13+.14*hash(id):radiusJ(phi,shape)*.992;
    float w=.128*sin(5.*y-a*1.35+phi*3.)+.05*sin(9.*y-a+id)+.024*sin(21.*y-a*2.+id);
    vec3 p=vec3(cos(psi),0.,sin(psi))*dist*(1.-.45*smoothstep(.0,2.,y));
    p.y=(sail?.38:rimJ(phi,shape)+.013)-y;
    p.xz+=smoothstep(0.,.6,y)*(vec2(w,.09*cos(y*5.-a+id))+
        vec2(.24*sin(y*2.5-a*.76+shape.x)-y*.24,.15*sin(y*3.-a)));
    vec3 center=centerJ(origin,shape);
    vec3 P=center+frameJ(shape)*p*origin.w;
    float width;
    if(sail){
        float ang=y*10.+a+phi;
        width=(.098+.062*cos(ang))*(.8+.17*sin(y*37.+phi))*(1.-.8*u);
        P+=origin.w*width*v*(rightV*cos(ang)+forwardV*sin(ang)+upV*.42*sin(y*24.+phi+a));
    }else{
        width=.006+.008*hash(id+6.);
        width*=.34+.67*sqrt(1.-u);
        P+=rightV*v*max(width*origin.w,1.58*distance(P,eye)/(res.y*lens));
    }
    world=P;
    vec3 hue=tint.rgb;
    if(!sail && i%5==0)hue=mix(hue,vec3(1.,.43,.047),.84);
    dye=vec4(hue*tint.w,sail?1.:0.);
    coord=vec3(y,v,u);
    gl_Position=project(P);
}
