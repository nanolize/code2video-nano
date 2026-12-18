uniform vec3 eye,forward,right;
uniform vec2 res,offset;
uniform float focal;
out vec3 st;
out vec3 rel;
flat out vec3 tint;
void main(){
    ivec2 patchId=ivec2(gl_InstanceID%780,gl_InstanceID/780)-390;
    vec2 id=vec2(patchId)+vec2(43,-681);
    vec3 r=hash(id);
    vec2 p=(id+.09+.82*r.xy)*5.7;
    float altitude=stone(p);
    float growth=stand(p);
    float size=(8.3+14.*r.z)*sqrt(growth);
    float range=detail(p);
    if(size<=3.||range<.01){
        gl_Position=vec4(-3.,-3.,0.,1.);
        return;
    }
    vec2 q=vec2(gl_VertexID%2,gl_VertexID/2);
    st=vec3(q,floor(4.*r.y));
    vec2 tangent=normalize(vec2(p.y-eye.z,eye.x-p.x));
    vec2 x=p+tangent*((q.x-.5)*.52*size);
    float y=altitude-.7+q.y*size;
    rel=vec3(x.x,y,x.y)-eye;
    float z=dot(forward,rel);
    vec2 screen=focal*vec2(dot(right,rel),-dot(cross(forward,right),rel)*res.x/res.y);
    gl_Position=vec4(screen-2.*offset*z/res,z-1.,z);
    float sunlit=textureLod(lightmap,uv(p),1.1).r;
    tint=vec3(r.x,sunlit,range);
}
