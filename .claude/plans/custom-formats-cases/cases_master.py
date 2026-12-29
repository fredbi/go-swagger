import sys,os
src=open(os.path.dirname(os.path.abspath(__file__))+'/cases_external.py').read().split("c={")[0]; exec(src)
c={}
for f,v in {'ulid':'01ARZ3NDEKTSV4RRFFQ69G5FAV','currency':'EUR','cidr':'10.0.0.0/8','uuid7':'01890a5d-ac96-774b-bcce-b302099a8057'}.items():
    kw=dict(typ='string',f=f)
    c[f'{f}-query']=spec(p('query',**kw)); c[f'{f}-qdefault']=spec(p('query',f', default: {v}',**kw))
    c[f'{f}-named']=spec(b(),d("{$ref: '#/definitions/Al'}",True)+"  Al: {type: string, format: %s}\n"%f)
    c[f'{f}-prop']=spec(b(),d('{type: string, format: %s}'%f))
for k,v in c.items():
    os.makedirs(f"{root}/k-{k}/server",exist_ok=True); open(f"{root}/k-{k}/s.yaml","w").write(v)
