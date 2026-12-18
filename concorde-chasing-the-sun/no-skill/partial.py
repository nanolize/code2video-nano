from review import *
def check(lo,hi):
 rows=[];prev=None
 with ThreadPoolExecutor(8) as ex:
  for d,y,r in ex.map(scan,((i,None) for i in range(lo,hi+1))):
   f=d['frame']
   dif=abs(y-prev).mean() if prev is not None and f not in cuts else 0
   prev=y;rows.append(dict(delta=float(dif),**d))
 table('partial_%04d_%04d'%(lo,hi),rows)
 print('Decoded',len(rows),'distinct',len({r['sha256'] for r in rows}),'min',min(q['mean'] for q in rows),'largest differences',[(r['frame'],round(r['delta'],3)) for r in sorted(rows,key=lambda a:-a['delta'])[:12]])
if __name__=='__main__':check(*map(int,sys.argv[1:]))
