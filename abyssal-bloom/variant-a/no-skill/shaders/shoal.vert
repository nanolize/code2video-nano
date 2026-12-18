out vec2 st;
out vec3 W;
flat out vec3 shade;
void main(){
    int i=gl_InstanceID;
    vec4 m=texelFetch(noiseTex,ivec2(i,123),0);
    vec4 q=texelFetch(noiseTex,ivec2(i,212),0);
    float a=m.w*TAU;
    float signX=i<30?1.:-1.;
    vec3 p=vec3((m.x-.5)*5.+signX*(-1.97+1.09*t),3.7+.41*sin(t*.91+a)+(m.y-.5)*1.57,5.+m.z*6.);
    if(i>=30)p+=vec3(.18,1.45,4.);
    vec2 corner=vec2(gl_VertexID%2,gl_VertexID/2)*2.-1.;
    vec2 r=corner;
    float size=.12+.22*q.x;
    r.x*=signX;
    float heading=.19*sin(a+t*1.94)-.08;
    r=rot(heading)*r;
    W=p+(rightV*r.x+upV*r.y)*size;
    st=corner;
    st.x*=1.+.081*sin(10.*t+a);
    st.y+=.17*max(.0,-st.x)*sin(14.*t+a);
    shade=vec3(q.y,sin(9.*t+a),q.z);
    gl_Position=project(W);
}
