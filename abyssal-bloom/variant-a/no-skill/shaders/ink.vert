layout(location=0) in vec2 xy;
void main(){
    gl_Position=vec4(2.*xy/vec2(560.,110.)-1.,0,1);
}
