in vec3 W,st;
flat in vec4 dye;
flat in float species;
out vec4 color;
void main(){
    float u=st.x, v=st.y;
    float shape=sqrt(max(0.,1.-v*v));
    float grain=n3(W*48.);
    float ca=caustic(W);
    float gloss=pow(sat(1.-abs(v-.42)),5.);
    vec3 albedo=dye.rgb;
    float scatter=st.z;
    if(species<.5){
        albedo*=.5+.99*grain;
        scatter*=.48+1.1*smoothstep(.38,.71,grain);
    }else if(species<1.5){
        albedo=mix(albedo*.29,albedo.gbr*.34+vec3(.58,.49,.19),scatter);
        scatter*=1.5;
    }else if(species<2.5){
        scatter*=.39+.55*pow(abs(v),5.)+.52*exp(-abs(v)*25.);
        scatter*=.9+.51*pow(.5+.5*sin(u*117.+abs(v)*4.),5.);
    }else{
        albedo*=.44+.15*sin(v*17.+u*3.)+.56*grain;
        scatter*=.18+1.74*smoothstep(.8,.93,u);
    }
    vec3 c=albedo*(.23+.67*shape+.22*v)*(.62+ca*1.7)+vec3(.27,.33,.25)*gloss*.37;
    if(act==2)c*=.069;
    float pulse=act==0?1.:.76+.39*sin(t*2.44-W.y*1.63+W.z*.86);
    c+=dye.rgb*scatter*dye.a*pulse*(.55+.66*shape);
    if(species==3.){
        float lip=length(vec2(v,(u-.89)*13.));
        c*=.03+.97*smoothstep(.63,.83,lip);
        c+=dye.rgb*(1.-smoothstep(.025,.14,abs(lip-.81)))*.64;
    }
    color=vec4(mist(c,W),1.);
}
