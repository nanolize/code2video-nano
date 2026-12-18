in vec2 st;
in vec3 W;
flat in vec3 shade;
out vec4 color;
void main(){
    vec2 p=st;
    float k=length(vec2((p.x-.098)*.54,p.y));
    bool tail=p.x<-.43 && abs(p.y)<(-p.x-.39)*.68 && p.x>-.72-abs(p.y)*.88;
    bool fin=abs(p.x+.19+p.y*.36)<.48-abs(p.y)*.87;
    if(k>.337 && !tail && !fin)discard;
    vec3 col=mix(vec3(.006,.025,.04),vec3(.33,.144,.018),shade.x);
    col*=.26+.74*smoothstep(-.02,.38,p.y);
    if(k<.34){
        col+=vec3(.18,.28,.26)*pow(sat(1.-abs(p.y-.075)*5.),3.)*sq(shade.y);
        if(length(p-vec2(.47,.052))<.058)col=vec3(.005);
    }
    color=vec4(mist(col,W)*.65,1.);
}
