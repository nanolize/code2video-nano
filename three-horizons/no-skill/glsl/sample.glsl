out vec4 color;
void main(){
    vec2 st=(gl_FragCoord.xy-vec2(640.,360.))/720.;
    vec3 c=vec3(0.);
    for(int i=0;i<SAMPLES;i++){
        vec2 off=vec2((float(i)+.5)/float(SAMPLES),fract((float(i)+.5)*.618034+.16))-.5;
        // Interleaved time samples integrate a 120 degree shutter at 24 fps.
        T=frameTime+(fract((float(i)+.5)*5./float(SAMPLES))-.5)/72.;
        if(SAMPLES==1) off=vec2(0.);
        c+=clamp(scene(st+off/720.),0.,32.);
    }
    color=vec4(c/float(SAMPLES),1.);
}
