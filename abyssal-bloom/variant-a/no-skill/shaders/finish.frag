uniform sampler2D frameA,frameB,lettering;
uniform float blend,seconds;
in vec2 uv;
out vec4 color;
float textAt(vec2 p){
    vec2 u=p/vec2(560.,110.);
    float f=0.;
    for(int j=0;j<4;j++)
    for(int i=0;i<4;i++){
        vec2 q=vec2(i,j)-1.5;
        f+=abs(texture(lettering,u+q/vec2(2240.,440.)).r);
    }
    return min(1.,f/16.);
}
void main(){
    vec2 tc=vec2(uv.x,1.-uv.y);
    vec3 c=mix(texture(frameA,tc).rgb,texture(frameB,tc).rgb,blend);
    float rise=smoothstep(.23,.89,t);
    float opacity=rise*(1.-smoothstep(2.66,3.36,t));
    vec2 p=gl_FragCoord.xy-vec2(54.,555.+9.*(1.-rise));
    if(opacity>.0){
        vec2 k=(p-vec2(148.,72.))/vec2(354.,106.);
        c*=1.-.71*exp(-dot(k,k))*opacity;
        if(p.x>0. && p.x<560. && p.y>0. && p.y<110.){
            float a=textAt(p);
            float shadow=textAt(p-vec2(.5,1.45));
            vec3 warm=vec3(1.,.842,.554);
            vec3 ink=p.y<31.?warm:vec3(.99,.985,.947);
            vec2 q=abs(p-vec2(207.,17.5));
            float line=(1.-smoothstep(.22,.82,q.y))*step(q.x,18.)*step(5.,q.x);
            float star=1.-smoothstep(2.72,3.8,q.x+q.y*.76);
            a=max(a,line+star);
            c=mix(c,ink,opacity*sat(a));
            c*=1.-opacity*.42*shadow*(1.-a);
        }
    }
    float grain=h2(gl_FragCoord.xy+floor(seconds*24.)*vec2(12.3,1.2))-.5;
    float outFade=1.-smoothstep(11.4,287./24.,seconds);
    color=vec4((c+.006*grain)*outFade,1.);
}
