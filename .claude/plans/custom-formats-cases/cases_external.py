import os,sys
root=sys.argv[1]
def spec(params="",defs="",hdr="",body=""):
    return f"""swagger: "2.0"
info: {{title: t, version: "1"}}
consumes: [application/json]
produces: [application/json]
paths:
  /x{'/{p}' if 'in: path' in params else ''}:
    post:
      operationId: doX
{('      parameters:'+chr(10)+params) if params else ''}
      responses:
        200:
          description: ok
{hdr}
{defs}
"""
def p(loc,extra="",typ="number",f="decimal"):
    n='p' if loc=='path' else 'amount'
    req=', required: true' if loc=='path' else ''
    return f"        - {{name: {n}, in: {loc}, type: {typ}, format: {f}{req}{extra}}}"
def arr(loc,extra="",f="decimal",typ="number"):
    return f"        - {{name: amount, in: {loc}, type: array, items: {{type: {typ}, format: {f}{extra}}}}}"
def h(x): return "          headers:\n            X-Amount: "+x
def d(prop,req=False):
    r="    required: [amount]\n" if req else ""
    return f"definitions:\n  Money:\n    type: object\n{r}    properties:\n      amount: {prop}\n"
def b(name="Money"): return f"        - {{name: body, in: body, schema: {{$ref: '#/definitions/{name}'}}}}"
D="type: number, format: decimal"
c={
 'q-opt':spec(p('query')),'q-req':spec(p('query',', required: true')),
 'path':spec(p('path')),'header':spec(p('header')),
 'form':spec(p('formData')).replace('consumes: [application/json]','consumes: [application/x-www-form-urlencoded]'),
 'q-default':spec(p('query',', default: 1.5')),'q-min':spec(p('query',', minimum: 1')),
 'q-enum':spec(p('query',', enum: [1, 2]')),
 'q-array':spec(arr('query')),'q-array-min':spec(arr('query',', minimum: 1')),
 'resp-header':spec(hdr=h('{%s}'%D)),'resp-header-array':spec(hdr=h('{type: array, items: {%s}}'%D)),
 'm-opt':spec(b(),d('{%s}'%D)),'m-req':spec(b(),d('{%s}'%D,True)),
 'm-min':spec(b(),d('{%s, minimum: 1}'%D)),'m-default':spec(b(),d('{%s, default: 1.5}'%D)),
 'm-enum':spec(b(),d('{%s, enum: [1, 2]}'%D)),'m-multipleOf':spec(b(),d('{%s, multipleOf: 0.01}'%D)),
 'm-array':spec(b(),d('{type: array, items: {%s}}'%D)),'m-map':spec(b(),d('{type: object, additionalProperties: {%s}}'%D)),
 'm-alias':spec(b(),d("{$ref: '#/definitions/Dec'}",True)+"  Dec: {%s}\n"%D),
 'm-alias-min':spec(b(),d("{$ref: '#/definitions/Dec'}",True)+"  Dec: {%s, minimum: 1}\n"%D),
 'body-prim':spec("        - {name: body, in: body, schema: {%s}}"%D),
 'resp-prim':spec(hdr="          schema: {%s}"%D),
 'cur-model':spec(b(),d('{type: string, format: currency}')),
 'cur-query':spec(p('query',typ='string',f='currency')),
 'sha-query':spec(p('query',typ='string',f='mydur')),
 'sha-model':spec(b(),d('{type: string, format: mydur}',True)),
 'str-query':spec(p('query',typ='string',f='plain')),
 'camel':spec(b(),d('{type: number, format: bigDecimal}')),
 'override-double':spec(b(),d('{type: number, format: double}')),
 'v2-alias':spec(b(),d('{type: number, format: v2dec}')),
}
for k,v in c.items():
    os.makedirs(f"{root}/{k}",exist_ok=True); open(f"{root}/{k}/s.yaml","w").write(v)
