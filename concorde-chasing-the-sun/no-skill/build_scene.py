import os,sys,time
sys.path.insert(0,os.getcwd())
from aircraft import *
from earth import *
from cabin import panel,lab
from crown import eclipse
from shots import cameras
for build in [plane,panel,lab,runway,planet,sky,mist,eclipse,cameras]:
 a=time.time();build();print(build.__name__,time.time()-a,len(b.objects),flush=True)
save('scene.blend' if tier=='final' else tier+'.blend')
