uniform sampler2D film,grain,zbuf;
uniform float t;
uniform vec2 screen;
varying vec2 coord;
float linear(float z){return .055/(1.-.9995*z);}
float lum(vec3 c){return dot(c,vec3(.299,.587,.114));}
vec3 blur(vec2 uv,vec2 scale,float l){
 vec2 p=vec2(scale.x,-scale.y);
 return (textureLod(film,uv-scale,l).rgb+textureLod(film,uv+scale,l).rgb+textureLod(film,uv+p,l).rgb+textureLod(film,uv-p,l).rgb)*.25;
}
vec3 mapFilm(vec3 x){
 return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);
}
void main(){
 vec2 uv=coord,px=1./screen;
 vec3 a=textureLod(film,uv,0.).rgb;
 vec3 close=blur(uv,px*.60,0.);
 a=mix(a,close,.23+.42*smoothstep(.049,.52,length(close-a)));
 float z=linear(texture(zbuf,uv).x),ao=0.;
 for(int i=0;i<8;i++){
 float j=float(i);
 vec2 dir=vec2(cos(j*2.399),sin(j*2.399));
 float q=linear(texture(zbuf,uv+dir*(.018+.013*j)*vec2(.5625,1.)/max(z,1.1)).r);
 float diff=z-q;
 ao+=smoothstep(.013,.094,diff)*(1.-smoothstep(.1,.66,diff));
 }
 a*=1.-ao*.059;
 vec3 b1=blur(uv,px*5.4,3.);
 vec3 b2=blur(uv,px*21.,5.);
 vec3 b3=blur(uv,px*74.,7.);
 a+=max(vec3(0.),b1-.32)*.17+max(vec3(0.),b2-.14)*.22+b3*.127;
 vec2 p=uv*2.-1.;
 a*=.904-.264*dot(p,p);
 vec3 color=pow(mapFilm(max(vec3(0.),a)),vec3(.50));
 color=mix(vec3(lum(color)),color,1.118);
 vec2 samplePos=(gl_FragCoord.xy+floor(t*24.+.001)*vec2(107.,73.))/256.;
 color+=(texture(grain,samplePos).x-.5)*.019;
 gl_FragColor=vec4(color*(min(1.,(45.-t)/.6)),1.);
}
