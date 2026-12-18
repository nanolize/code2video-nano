// Filter only the high-curvature outliers left where two strata meet.
uniform sampler2D bedrock;
out float height;
void main(){
    vec2 p=gl_FragCoord.xy*grid/span;
    float h=textureLod(bedrock,p,0.).x;
    float smoothH=0.;
    for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){
        smoothH+=textureLod(bedrock,p+grid*vec2(i,j)/span,0.).r*.04;
    }
    float f=ss(0.,85.,abs(h));
    height=mix(smoothH,h,.35+.56*f);
    float limit=(.34+1.83*f)*grid;
    height=clamp(height,smoothH-limit,smoothH+limit);
}
