flat in vec4 O,S,C;
out vec4 color;
float bell(vec3 p){
    float a=atan(p.z,p.x);
    float r=length(p.xz);
    float y=p.y-rimJ(a,S)*smoothstep(.35,1.,r);
    float h=.84+.094*pulse(S);
    float radius=radiusJ(a,S);
    float flare=.104*exp(-abs(y)*8.);
    float arc=length(vec2(r/(radius-.085+flare),max(y-.067,0.)/h));
    return max((arc-1.)*.77,-y);
}
vec3 layer(vec3 p,vec3 v,out float alpha){
    float a=atan(p.z,p.x);
    float r=length(p.xz);
    float h=p.y-rimJ(a,S)*smoothstep(.35,1.,r);
    vec3 normal=normalize(vec3(p.x,h*1.23,p.z));
    float facing=abs(dot(normal,v));
    float edge=pow(1.-facing,3.);
    float rim=(1.-smoothstep(.006,.065,abs(h)))*smoothstep(-.102,.009,r-radiusJ(a,S));
    float vein=a*12.+phase(S)*.58+.51*sin(h*8.+a*3.);
    float ribs=pow(.5+.5*sin(vein),14.);
    float lace=pow(.5+.5*cos(vein*3.+h*3.),9.);
    vec2 grain=vec2(a*22.92,h*37.);
    vec2 j=noise4(floor(grain)).xy;
    float spot=1.-smoothstep(.02,.18,length(fract(grain)-.27-j*.46));
    float motes=spot*smoothstep(.48,.85,j.x);
    float suture=pow(.5+.5*sin(vein+.43*sin(h*14.)),57.);
    float pearls=pow(.5+.5*cos(99.*h+sin(a*24.)),5.)*suture;
    float shell=.058+.4*edge+.29*rim+.104*ribs+.072*lace+.58*pearls;
    float gloss=pow(sat(dot(reflect(v,normal),normalize(vec3(-.57,.86,-.14)))),17.);
    float layers=1.-smoothstep(.006,.022,abs(h-.112-.018*cos(vein*2.)));
    float energy=.82+.22*sin(phase(S)-h*6.);
    vec3 hue=mix(C.rgb,C.bgr,.27*(.5+.5*cos(vein*.5)));
    vec3 col=hue*(shell*1.22+edge*.37+.69*layers+rim*1.23+
                    (1.-sat(h))*(.23*ribs+.083*lace)+motes*1.7)*energy;
    col+=(.35*C.rgb+.65)*(.18*gloss+.17*edge+rim*.42+spot*.087+.12*layers+.41*pearls);
    alpha=sat(.15+.4*edge+.54*rim+.095*lace);
    if(act==2){col*=.137;alpha=sat(alpha+.62);}
    float under=mix(.084,1.,smoothstep(.0,.11,h)+rim);
    alpha*=under;return col*under;
}
void main(){
    vec3 rd=getRay(gl_FragCoord.xy);
    vec3 center=centerJ(O,S);
    mat3 m=frameJ(S);
    vec3 ray=rd*m,ro=(eye-center)*m/O.w;
    float b=dot(ro,ray);
    float disc=b*b-dot(ro,ro)+1.68;
    if(disc<0.)discard;
    float d=-b-sqrt(disc);
    vec3 p;
    for(int i=0;i<96;i++){
        p=ro+ray*d;
        float dist=bell(p);
        if(dist<.0024)break;
        if(d+b>1.31)discard;
        d+=.69*dist;
    }
    vec3 w=center+m*p*O.w;
    gl_FragDepth=depthAt(w);
    float alpha;
    vec3 c=layer(p,ray,alpha);
    // Integrate the softly scattering gel, four horseshoe organs, canals
    // and the inner membrane, including the far side of the bell.
    vec3 glow=vec3(0);
    float thickness=0.;
    vec3 q=p;
    float stepLen=.034;
    for(int i=0;i<60;i++){
        q+=ray*stepLen;
        float sd=bell(q);
        if(sd>.003){
            float dummy;
            glow+=.37*layer(q,ray,dummy);
            break;
        }
        float a=atan(q.z,q.x);
        float r=length(q.xz);
        float y=q.y+.04;
        float l=length(vec2(r,y*1.18));
        float canal=pow(.5+.5*cos(8.*a+sin(y*5.+phase(S))),6.);
        float ring=length(vec2(length(abs(q.xz)-vec2(.2))-.165,y-.38+.33*r*r));
        float core=exp(-sq(ring*17.))+.17*exp(-sq(ring*6.));
        float mass=exp(-sq((l-.685)*16.))*smoothstep(.0,.25,y);
        glow+=C.rgb*(.045+.36*canal)*mass*stepLen*7.;
        glow+=(.71*C.rgb+vec3(.25,.065,.025))*core*stepLen*5.5;
        thickness+=stepLen;
    }
    c+=glow*(act==2?.17:.59)+C.rgb*.046*thickness;
    alpha=sat(alpha+.145*thickness);
    vec3 tr=absorb(length(w-eye));
    if(act==2) {
        alpha=max(.42,alpha);
        color=vec4(c*tr*C.w+vec3(.001,.013,.024)*alpha,alpha);
    } else color=vec4(mist(vec3(0),w)*alpha+c*tr*tr*C.w*.73,alpha);
}
