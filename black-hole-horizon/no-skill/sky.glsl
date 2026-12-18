// Emissive interstellar gas evaluated in sky coordinates for six HDR cubemap faces.
uniform highp sampler3D nebula;
varying vec3 sphere;
const mat3 shift=mat3(.00,.8,.6,-.80,.36,-.48,-.60,-.48,.64);
float clouds(vec3 p){
  float f=0.,gain=.54;
  for(int i=0;i<8;i++){
    f+=gain*texture(nebula,p/96.).r;
    p=shift*p*2.07+vec3(1.3,4.,2.);
    gain*=.56;
  }
  return f-.605;
}
void main(){
  vec3 d=normalize(sphere);
  vec3 n=normalize(vec3(.22,.97,-.105));
  float h=dot(n,d);
  vec3 q=d*4.+vec3(11.,22.,4.);
  vec3 warp=texture(nebula,q/96.).rgb-.5;
  float f=clouds(q*1.7+warp*.75);
  vec3 p=q+warp*.18+.17*f;
  float dust=clouds(p*6.1);
  float fine=clouds(q*55.+dust*1.5);
  float mid=h+.24*f+.07*dust+.026*fine;
  float belt=exp(-abs(mid)*8.);
  float lanes=exp(-abs(mid+.055*dust)*38.);
  float core=pow(max(0.,dot(d,normalize(vec3(-.32,.11,-1.)))),5.);
  float density=exp(3.7*f+2.5*dust+1.9*fine);
  float atten=exp(-max(0.,.51+f*1.3-dust*2.8+fine*1.4)*lanes*5.5);
  vec3 cold=vec3(.32,.55,1.);
  vec3 warm=vec3(1.,.59,.32);
  vec3 gas=mix(cold,warm,smoothstep(-.18,.55,core*.56+f*1.8-dust*.6));
  vec3 light=vec3(.00052,.00084,.00185);
  light+=vec3(.002,.0035,.007)*density*.5;
  light+=gas*(.037+.063*core)*belt*density*atten;
  light+=(vec3(.05,.063,.092)+core*vec3(.18,.095,.05))*lanes*atten*exp(3.*fine);
  light+=vec3(.34,.48,.9)*.015*exp(-20.*abs(h-.12+.2*dust))*max(.0,1.-dust*8.)*density;
  gl_FragColor=vec4(light,1.);
}
