uniform sampler2D source;
uniform vec2 delta;
in vec2 uv;
out vec4 color;
void main(){
    vec3 c=texture(source,uv).rgb*.227027;
    for(int i=-1;i<=1;i+=2){
        vec2 d=delta*float(i);
        c+=texture(source,uv+d*1.384615).rgb*.316216;
        c+=texture(source,uv+d*3.230769).rgb*.070270;
    }
    color=vec4(c,1.);
}
