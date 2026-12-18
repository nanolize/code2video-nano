out vec4 color;
void main(){
    uvec4 u=uvec4(1,2,3,4)+4u*(uint(gl_FragCoord.x)+512u*uint(gl_FragCoord.y));
    u^=u>>16u;u*=0x7feb352du;u^=u>>15u;u*=0x846ca68bu;u^=u>>16u;
    color=vec4(u)/4294967296.;
}
