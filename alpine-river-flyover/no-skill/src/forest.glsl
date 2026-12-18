layout(location=0) out float alt;
layout(location=1) out vec2 canopy;
void main(){
    vec2 p=at(gl_FragCoord.xy);
    float rock=stone(p), h=rock, tree=0., shade=0.;
    vec2 cell=floor(p/5.7);
    if(rock>-12. && rock<610.){
        for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
            vec2 id=cell+vec2(i,j);
            vec3 r=hash(id);
            vec2 pos=(id+.09+.82*r.xy)*5.7;
            float d=length(p-pos);
            if(d<5.5){
                float growth=stand(pos);
                float size=(8.3+14.*r.z)*sqrt(growth);
                float y=size-d*(4.0+ns(p/1.6)*1.21+.61*r.x)+stone(pos);
                if(y>h && size>3.){
                    tree=ss(0.,2.,y-rock);
                    h=y;
                    shade=.3+.5*r.x+.2*noise(p/1.5);
                }
            }
        }
    }
    alt=h;canopy=vec2(tree,shade);
}
