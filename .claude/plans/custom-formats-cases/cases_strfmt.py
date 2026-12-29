import sys,os
src=open(os.path.dirname(os.path.abspath(__file__))+'/cases_external.py').read().split("c={")[0]; exec(src)
C="type: string, format: currency"
X="type: number, format: decimal, x-go-type: {type: Decimal, import: {package: github.com/shopspring/decimal}, hints: {noValidation: true}}"
kw=dict(typ='string',f='currency')
c={'q':spec(p('query',**kw)),'q-default':spec(p('query',', default: EUR',**kw)),'q-enum':spec(p('query',', enum: [EUR, USD]',**kw)),
'q-array':spec(arr('query',**kw)),'q-array-default':spec(arr('query',**kw).replace('}}',"}, default: [EUR]}")),'path':spec(p('path',**kw)),
'resp-header':spec(hdr=h('{%s}'%C)),'resp-header-default':spec(hdr=h('{%s, default: EUR}'%C)),'resp-header-array':spec(hdr=h('{type: array, items: {%s}}'%C)),
'm-req':spec(b(),d('{%s}'%C,True)),'m-default':spec(b(),d('{%s, default: EUR}'%C)),'m-enum':spec(b(),d('{%s, enum: [EUR, USD]}'%C)),
'm-minlen':spec(b(),d('{%s, minLength: 3}'%C)),'m-array':spec(b(),d('{type: array, items: {%s}}'%C)),
'm-alias':spec(b(),d("{$ref: '#/definitions/Cur'}",True)+"  Cur: {%s}\n"%C),'body-prim':spec("        - {name: body, in: body, schema: {%s}}"%C),
'xgo-opt':spec(b(),d('{%s}'%X)),'xgo-req':spec(b(),d('{%s}'%X,True)),'xgo-min':spec(b(),d('{%s, minimum: 1}'%X)),
'xgo-ref':spec(b(),d("{$ref: '#/definitions/Dec'}",True)+"  Dec: {%s}\n"%X)}
for k,v in c.items():
    os.makedirs(f"{root}/c-{k}",exist_ok=True); open(f"{root}/c-{k}/s.yaml","w").write(v)
