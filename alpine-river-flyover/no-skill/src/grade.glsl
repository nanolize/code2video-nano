uniform sampler2D radiance;
uniform sampler2D second;
uniform vec2 res;
uniform float dissolve,seconds;
out vec4 color;
vec3 stock(sampler2D img,vec2 coord){
    float softness=1.45*(4.*dissolve*(1.-dissolve));
    vec3 c=textureLod(img,coord,softness).rgb;
    vec3 scatter=vec3(0.);
    for(int i=1;i<7;i++){
        vec3 l=textureLod(img,coord,float(i)+.34).rgb;
        scatter+=l*.016;
    }
    c=c*.914+scatter;
    c*=1.-.26*dot(2.*coord-1.,2.*coord-1.);
    c=pow(c,vec3(1.296))*1.243;
    c=c/(.52+c);
    c=pow(c,vec3(.484,.465,.452));
    return mix(vec3(dot(c,vec3(.27,.63,.1))),c,1.16);
}
void main(){
    vec2 q=gl_FragCoord.xy/res;
    vec3 c=stock(radiance,q);
    if(dissolve>0.){
        vec3 old=stock(second,q);
        float x=dissolve;
        // In the last dissolve let the star field arrive from the upper sky.
        if(seconds>49.)x=sat(x+.63*(q.y-.5)*(4.*x*(1.-x)));
        c=mix(c,old,x);
    }
    c*=ss(0.,1.48,seconds)*(1.-ss(58.05,60.,seconds));
    float grain=(rn(gl_FragCoord.xy)-.5)*.004;
    color=vec4(c+grain,1.);
}
