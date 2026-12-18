uniform int level;
out float maxh;
void main(){
    ivec2 k=ivec2(gl_FragCoord.xy);
    float h=-9999.;
    if(level==0){
        for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){
            ivec2 cell=clamp(k+ivec2(i,j),ivec2(0),textureSize(surface,0)-1);
            float y=texelFetch(surface,cell,0).x;
            if(scene==1)y=mix(y,texelFetch(ground,cell,0).x,detail(at(vec2(cell)+.5)));
            h=max(h,y);
        }
    }else{
        for(int j=-1;j<=2;j++) for(int i=-1;i<=2;i++)
            h=max(h,texelFetch(bounds,clamp(k*2+ivec2(i,j),ivec2(0),textureSize(bounds,level-1)-1),level-1).x);
    }
    maxh=h;
}
