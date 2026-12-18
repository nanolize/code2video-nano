out float height;
vec2 grad(vec2 i){
    float a=rn(i)*6.283185;
    return vec2(cos(a),sin(a));
}
float perlin(vec2 p){
    vec2 i=floor(p), f=fract(p), u=f*f*f*(f*(f*6.-15.)+10.);
    vec2 x=vec2(1,0),y=x.yx;
    return 1.6*mix(mix(dot(grad(i),f),dot(grad(i+x),f-x),u.x),
        mix(dot(grad(i+y),f-y),dot(grad(i+1.),f-1.),u.x),u.y);
}
float summit(vec2 p,vec2 center,float aspect,float angle,float h){
    vec2 q=p-center;
    vec2 v=vec2(cos(angle),sin(angle));
    q=vec2(dot(q,v)*aspect,dot(q,perp(v)));
    return h - length(q)*.91;
}
float massif(vec2 p){
    vec2 k=p+vec2(7.81,-5.79)*float(scene+2)*723.;
    vec2 r=p+warp(k/1420.)*168.+warp(k/348.)*32.;
    float dist=abs(r.x-lane(r.y));
    float q = perlin(k/2010.)*.62 + perlin(rot(k)/930.)*.28 + perlin(k/450.)*.108;
    float ridge = abs(perlin(rot(k)/1491.+q*.27));
    float mountain = 1110.+q*839.-ridge*684.+perlin(k/3540.)*467.;
    float width=620.+155.*sin(r.y*.003);
    float slope=.62;
    if(scene==0){
        width=925.+320.*cos(.00182*r.y);
        mountain=max(mountain,max(summit(r,vec2(-2310,-530),.48,1.9,1430.),summit(r,vec2(2710,1660),.45,.8,1610.)));
    }
    if(scene==1){
        width=365.+85.*cos(.002*r.y); slope=.45;
        mountain=max(mountain,summit(r,vec2(-1970,100),.58,2.3,1800.));
        mountain=max(mountain,summit(r,vec2(1730,-1510),.51,.9,1250.));
    }
    if(scene==2){width=493.+251.*cos(.0022*r.y-.5);slope=.46;}
    float bank=(dist-width)*slope+q*323.;
    float base=min(mountain,bank);
    if(scene==3){
        float a=summit(r,vec2(-680,-1580),.56,2.1,2080.);
        float b=summit(r,vec2(1330,390),.72,1.12,2470.);
        float c=summit(r,vec2(750,2620),.43,.39,2140.);
        base=max(mountain+390.,max(max(a,b),c)+q*226.-132.*ridge);
    }
    if(scene==4){
        base=min(mountain-370.,(dist-1280.)*.29+q*655.);
        base=max(base,-250.+q*375.);
    }
    if(scene==5){
        base=min(mountain, (dist-1230.)*.64+q*264.);
        base=max(base,summit(r,vec2(-2140,-960),.46,1.74,1470.)+q*210.);
        base=max(base,summit(r,vec2(2740,1120),.39,1.05,1275.)+q*210.);
    }
    // Outcrops isolated by tidal channels
    if(scene!=3){
        float keys=105.*perlin(k/637.)+34.*perlin(k/194.)-90.;
        if (scene==1||scene==2) keys+=54.;
        base=max(base,keys-max(0.,width*.77-dist)*.7);
    }
    return base + (19.+ss(-15.,370.,base)*40.)*(perlin(k/344.)+.47*perlin(rot(k)/154.));
}
// Locally oriented strata. Each octave follows the steeper paths cut by the last one.
vec2 channel(vec2 p,vec2 v){
    vec2 cell=floor(p);
    vec2 sc=vec2(0);
    float wt=0.;
    for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){
        vec2 id=cell+vec2(x,y);
        vec2 f=p-id-hash(id).xy*.74-.13;
        float w=max(0.,exp2(-4.8*dot(f,f))-.004);
        float a=dot(f,v)*6.283185;
        sc+=vec2(cos(a),sin(a))*w;
        wt+=w;
    }
    return sc/(wt+.0001);
}
void main(){
    vec2 p=at(gl_FragCoord.xy);
    float h=massif(p);
    vec2 slope=vec2(massif(p+vec2(4,0))-massif(p-vec2(4,0)),massif(p+vec2(0,4))-massif(p-vec2(0,4)))*.125;
    float amp=(.30+.7*ss(20.,660.,h))*(.24+.76*ss(.0,.7,length(slope)));
    vec2 k=p+vec2(1391.7,71.3)*float(scene);
    float l=291.;
    float a=41.*amp*(.15+.85*ss(2.,95.,abs(h)));
    for(int i=0;i<7;i++){
        vec2 t=perp(normalize(slope+vec2(.0003)));
        vec2 c=channel(k/l,t);
        h+=c.x*a;
        slope-=t*c.y*a*4.8/l;
        a*=.513;
        l*=.49;
    }
    float f=ss(-10.,170.,h);
    h+=(2.+f*3.)*(ns(k/39.)+.66*ns(rot(k)/17.)+.35*ns(k/8.4)+.19*ns(rot(k)/4.)+.12*ns(k/2.));
    height=h;
}
