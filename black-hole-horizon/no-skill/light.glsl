precision highp float;
uniform highp sampler3D volume;
uniform sampler2D gas;
uniform samplerCube universe;
uniform vec3 eye;
uniform vec2 frustum,pixel,jitter;
uniform mat4 rotationCam;
uniform float clock,spinRate;
varying vec2 uvFilm;
const float TAU=6.28318530718;
const float RS=.38490017946;
float footprint=0.;
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float bell(float x){return exp(-x*x);}
vec4 grain(vec2 xy){return textureLod(gas,xy/vec2(32.,1024.),0.);}
vec4 filtered(vec2 xy,float rate){
    return textureLod(gas,xy/vec2(32.,1024.),clamp(log2(max(1.,footprint*rate)),0.,4.8));
}
vec4 flow(vec3 p){return texture(volume,p/96.);}
float phase(float x){return fract(x+.5)-.5;}

// Two time windows for shear. Each eddy is advected with the local orbital velocity.
vec2 spiral(float a,float r,float z,float t){
    float turns=.35*pow(r,-1.39);
    float age=fract(t*.31);
    float b=a-(age-.5)*turns/.31;
     
    float h=log(r)+.060*t;
    vec2 P=vec2(b,h*.22);
    vec3 slow=filtered(P*32.+z*.012,15.).rgb-.5;
    P+=vec2(.012,.007)*slow.rb;
    float eddy=filtered(P*vec2(96.,76.)+slow.g,48.).g-.5;
    P+=vec2(.005,.005)*eddy;
    P.y+=.056*h+.009*slow.g;
    vec4 w=filtered(P*vec2(96.,166.)+vec2(z*.022,z*.081),78.);
    vec4 y=filtered(P*vec2(224.,455.)+w.g*.48+z*.41,194.);
    vec4 m=filtered(P*vec2(544.,1160.)+y.g*.63+z*.93,420.);
    return vec2(.45*slow.g+.58*w.r+.35*y.r+.31*m.r-.62+.38*eddy,
        w.g*.62+y.b*.27+m.b*.11);
}
vec2 streams(float a,float r,float z){
    float t=clock+.2;
    float f=smoothstep(0.,1.,abs(2.*fract(.31*t)-1.));
    return mix(spiral(a,r,z,t),spiral(a,r,z,t+1.6129032),f);
}
float fire(float r,float a){
    float theta=TAU*(a-.25-.19*(clock-2.5));
    float dt=clock-2.22-.3*(r-1.2)-.81*(1.-cos(theta));
    float pulse=bell((clock-2.58)/.21);
    return smoothstep(-.14,.26,dt)*(.92+2.4*bell((dt-.18)*3.)+4.5*pulse);
}
vec3 thermal(float x){
    return mix(vec3(1.,.115,.012),vec3(1.,.405,.075),smoothstep(.0,1.15,x))
        +vec3(.0,.22,.32)*smoothstep(.61,1.8,x);
}
// Thin radiating layer with an inner transonic plunge region.
void photosphere(vec3 p,vec3 dir,inout vec4 ray){
    float r=length(p.xz);
    if(r>6.4 || r<.82)return;
    float a=atan(p.x,p.z)/TAU;
    float lit=fire(r,a);
    if(lit<=0.)return;
    float impact=length(cross(p,dir));
    float direct=distance(eye,p)/r/(.08+abs(dir.y));
    float indirect=length(eye)/max(.02,impact-1.)*(.85+.46*r);
    footprint=1.21*pixel.y*frustum.y*mix(direct,indirect,smoothstep(-.25,.25,dot(p,dir)/r));
    vec2 g=streams(a,r,0.);
    float h=log(r);
    float scar=filtered(vec2(12.,h*100.+clock*2.25+g.x*.6),101.).g;
    float filament=filtered(vec2(18.,h*490.+clock*9.5+scar*1.3),510.).r;
    float ribbon=g.x+.52*(scar-.5)+.42*(filament-.5);
    float density=exp(4.0*ribbon)*(1.+.51*smoothstep(.0,.03,footprint));
    float edge=smoothstep(1.00,1.245,r+.14*g.x);
    float inner=.045*smoothstep(.83,1.13,r)*pow(1.07/r,2.);
    float fade=1.-smoothstep(3.1,6.4,r-.6*g.x);
    float ring=bell((h-.24-.021*g.x)/.052)+.63*bell((h-.33)/.024);
    float dop=(p.z*dir.x-p.x*dir.z)/r;
    float D=1.-.34*dop/sqrt(r);
    float power=pow(1.35/r,3.80);
    float T=power*.75+.26*ring+.4*ribbon+.15*D;
    float flux=(edge*(1.+ring*1.3)+inner)*power*fade*lit*D*D;
    float local=smoothstep(.06,.68,distance(eye,p));
    float plunge=smoothstep(.004,.072,abs(dir.y));
    vec3 result=thermal(T)*(.96*flux*density)*local*plunge;
    float depth=(edge+.3*inner)*fade*sat(lit*2.)*(.50+.10*min(density,2.))*(1.-.76*smoothstep(1.65,3.3,r));
    ray.rgb+=ray.a*result;
    ray.a*=1.-sat(depth*local*plunge);
}
// Magnetised low-density material above and below the disc.
void corona(vec3 p,vec3 dir,float r,float stepLen,inout vec4 ray){
    float alt=p.y/r;
    float a=atan(p.x,p.z)/TAU;
    float lit=fire(r,a);
    if(lit<=0.)return;
    float h=log(r);
    float spin=.37*pow(r,-1.38);
    float age=fract(clock*.32);
    vec2 x=vec2(a*32.-(age-.5)*100.*spin,h*31.+clock*1.8);
    vec2 y=x+vec2((age<.5?-50.:50.)*spin,19.);
    float blend=abs(2.*age-1.);
    vec4 large=mix(grain(x),grain(y),blend);
    float z=alt*68.-(large.g-.5)*1.45;
    float u=abs(z);
    if(u>3.)return;
    vec4 mid=mix(grain(x*vec2(2.,3.)+z*1.2+large.b),grain(y*vec2(2.,3.)+z*1.2+large.b),blend);
    float density=exp(5.7*(large.r-.5)+4.35*(mid.g-.5)-2.15*u);
    float edge=smoothstep(.95,1.27,r+.23*(large.r-.5));
    float fade=(1.-smoothstep(3.4,6.15,r))*edge;
    float emit=stepLen*6.4/r*density*fade*sat(lit*3.);
    emit*=smoothstep(.04,.72,distance(eye,p));
    float D=1.-.36*(p.z*dir.x-p.x*dir.z)/(r*sqrt(r));
    float f=pow(1.44/r,3.12);
    vec3 col=thermal(.86*f+.23*large.b+.31*mid.r-.15*u);
    ray.rgb+=ray.a*emit*col*f*(.95*lit*D);
    ray.a*=exp(-emit*.24);
}
float frontOfJet(){
    float t=max(0.,clock-13.60);
    return t*(.95+t*.89);
}
vec3 jet(vec3 p,float r){
    float h=abs(p.y);
    float front=frontOfJet();
    if(h<.64 || h>front+.9)return vec3(0.);
    float body=smoothstep(-.38,.63,front-h)*smoothstep(.7,1.28,h);
    float pulse=1.+2.*bell((front-h-.27)*1.55);
    float sg=sign(p.y);
    float t=clock-13.60;
    vec2 q=p.xz;
    float phase=h*2.4-t*4.8+sg;
    float w=.021+.055*h+.038*bell((h-1.)*3.)+.019*sin(h*4.8-t*1.4);
    q+=.15*w*vec2(cos(phase),sin(phase));
    float R=length(q)/w;
    if(R>3.7)return vec3(0.);
    float eta=h-t*2.85;
    float a=atan(q.x,q.y);
    vec3 point=vec3(q/w*4.8+vec2(1.2*sin(phase),1.1*cos(phase)),eta*2.8+sg*15.);
    vec3 turbulent=flow(point).rrg*.62+flow(point*2.75).grb*.38;
    float detail=exp(5.3*(turbulent.g-.5));
    float shell=bell((R-.88-.3*turbulent.x)*6.);
    float helix=bell((R-.65-.21*cos(3.*a-3.8*h+6.*t))*9.);
    float head=1.+.6*pow(.5+.5*sin(h*8.-t*8.+turbulent.r*4.),6.);
    float core=bell(R*3.9)+bell(R*9.)*1.4;
    float thread=bell((R-1.34+.17*sin(a*3.+3.4*h-7.*t)+.21*cos(phase*1.54))*14.);
    float spray=bell((R-1.76+.32*cos(a*2.-phase*1.8))*12.);
    float beam=.052*bell(R*.6)+(.45*shell+.61*helix+.28*bell(R*1.5)+.39*thread+.14*spray)*detail;
    return body*pulse*head/w*(vec3(1.15,1.85,3.)*core*detail+vec3(.095,.41,1.21)*beam)
      *pow(1.55/h,1.45)*(1.-smoothstep(7.,10.,h));
}
void main(){
    vec2 film=(uvFilm+jitter*pixel)*2.-1.;
    vec3 rd=mat3(rotationCam)*normalize(vec3(film*frustum,-1.));
    vec3 p=eye;
    float d=length(p);
    vec3 rr=p/d;
    float inward=dot(rr,rd);
    float mass=mix(.52,1.,smoothstep(-.5,2.74,clock));
    vec3 tang=(rd-rr*inward)*inversesqrt(1.-RS*mass/d);
    vec3 v=tang+rr*inward;
    float b=d*length(tang);
    float k=1.5*RS*mass*b*b;
    vec4 ray=vec4(0.,0.,0.,1.);
    float dist=d;
    // Integrate the Schwarzschild null orbit in its plane, with adaptive
    // velocity-Verlet steps. The disc can be encountered multiple times.
    vec3 accel=-p*(k/pow(d,5.));
    float jfront=frontOfJet();
    for(int i=0;i<175;i++){
        float h=abs(p.y);
        if(dist<.394*mass || ray.a<.001){ray.a=0.;break;}
        if(dist>18. && dot(p,v)>0.)break;
        if(i==174)ray.a=0.;
        float stepLen=dist*.079;
        stepLen*=mix(.46,1.,smoothstep(1.05,1.85,dist));
        bool plasma=(clock>1.98 && dist<6.26 && dist>.915);
        if(plasma){
            float margin=h-.051*dist;
            float skip=margin/(.0001+abs(v.y));
            stepLen=min(stepLen,max(dist*mix(.024,.011,smoothstep(.04,.27,abs(v.y))),skip));
        }
        bool nearAxis=false;
        if(jfront>.1 && h>.46 && h<min(10.,jfront+1.55)){
            float off=length(p.xz)-(.139+.138*h);
            stepLen=min(stepLen,max(.007+.005*h,off*.76));
            nearAxis=(off<.01);
        }
        vec3 dp=stepLen*(v+.5*stepLen*accel);
        vec3 mid=p+dp*.5;
        if(nearAxis)ray.rgb+=jet(mid,dist)*ray.a*stepLen;
        if(plasma && abs(mid.y)<dist*.059)corona(mid,v,length(mid),stepLen,ray);
        if((p.y>0.)!=((p.y+dp.y)>0.) && clock>1.98)
            photosphere(p-dp*(p.y/dp.y),v,ray);
        p+=dp;
        dist=length(p);
        vec3 next=-p*(k/pow(dist,5.));
        v+=.5*stepLen*(accel+next);
        accel=next;
    }
    vec3 skyDir=normalize(v);
    float lod=clamp(1.15*log2(1.+.24/max(.002,abs(b-mass)))-.20,0.,6.);
    float sweep=smoothstep(4.,7.,clock)*(1.-smoothstep(11.5,14.7,clock));
    vec3 back=vec3(0.);
    if(ray.a>0.){
        vec3 shutter=cross(vec3(0.,1.,0.),skyDir)*(.0057*spinRate);
        float blur=max(.24+.74*sweep,lod);
        for(int i=0;i<7;i++){
            float tick=(float(i)-3.)/7.;
            vec3 sky=textureLod(universe,skyDir+tick*shutter,blur).rgb;
            back+=sky/(1.+.085*max(sky.b,sky.r));
        }
        back*=(1.-.60*sweep)/7.;
    }
    ray.rgb+=back*ray.a;
    float t=clock;
    float edge=b-mass;
    float ignition=fire(1.3,atan(film.x,film.y)/TAU);
    float width=.0016+.70*d*frustum.y*pixel.y;
    float rim=bell((edge+.0001)/width)*.68+bell(edge/.017)*.062;
    ray.rgb+=vec3(1.,.58,.28)*rim*ignition;
    ray.rgb+=vec3(.18,.29,.45)*rim*.086*(1.-smoothstep(1.95,2.45,t));
    gl_FragColor=vec4(ray.rgb,1.);
}
