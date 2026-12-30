"""Compile Open XML SDK v3.3.0 data/ into native Blood tables. No build-time dependency."""
import json, re, sys
from collections import defaultdict
from pathlib import Path

data = Path(sys.argv[1])
schemas = [json.loads(p.read_text()) for p in sorted((data/'schemas').glob('*.json'))]
types = {t['Name']:t for s in schemas for t in s.get('Types',[]) if not t.get('IsAbstract')}
bases = {(s['TargetNamespace'],t.get('ClassName')):t for s in schemas for t in s.get('Types',[]) if t.get('IsAbstract')}
uris = {n['Prefix']:n['Uri'] for n in json.loads((data/'namespaces.json').read_text())}
enums = {(s['TargetNamespace'],e['Name']):[i['Value'] for i in e.get('Facets',[])] for s in schemas for e in s.get('Enums',[])}
ids = {key:str(i+1) for i,key in enumerate(types)}
rows = ['N '+uri+' '+p for p,uri in uris.items() if uri and p]
# Only unconditional numeric conjunctions can be translated safely.
limits = defaultdict(list)
for rule in json.loads((data/'schematrons.json').read_text()):
    terms = [re.fullmatch(r'@\w+:(\w+) (>=|<=) (-?\d+)', t) for t in rule['Test'].split(' and ')]
    if all(terms) and len({m[1] for m in terms})==1:
        for term in terms:
            limits[rule['Context'],term[1]].append(term[2][0]+term[3])

def compile_particle(tree):
    edges = defaultdict(list)
    def node():
        i=len(edges)
        edges[i]=[]
        return i
    def build(t,a,b):
        kind=t.get('Kind')
        rep=t.get('Occurs')
        if rep:
            lo=rep[0].get('Min',0)
            hi=rep[0].get('Max',0)
            unit=dict(t,Occurs=None)
            for _ in range(lo):
                c=node()
                build(unit,a,c)
                a=c
            edges[a].append(('',b))
            if hi==0 or hi>16:
                build(unit,a,a)
            else:
                for _ in range(hi-lo):
                    c=node()
                    build(unit,a,c)
                    a=c
                    edges[a].append(('',b))
        elif kind in ('Sequence','Group'):
            for item in t.get('Items',[]):
                c=node()
                build(item,a,c)
                a=c
            edges[a].append(('',b))
        elif kind=='Choice':
            for item in t.get('Items',[]): build(item,a,b)
        elif kind=='All':
            edges[a].append(('',b))
            for item in t['Items']: build(item,a,a)
        else:
            edges[a].append((t.get('Name','*'),b))
    edges[0]=[]
    edges[1]=[]
    build(tree,0,1)
    def closure(q):
        todo=list(q)
        for n in todo:
            for label,target in edges[n]:
                if not label and target not in q:
                    q.add(target)
                    todo.append(target)
        return frozenset(q)
    q=[closure({0})]
    result=[]
    for current in q:
        transitions=defaultdict(set)
        for n in sorted(current):
            for label,target in edges[n]:
                if label: transitions[label].add(target)
        out=[]
        for label,targets in sorted(transitions.items()):
            dest=closure(targets)
            if dest not in q:q.append(dest)
            out.append((label.split('/')[-1],ids.get(label,'0'),q.index(dest)))
        result.append((1 in current,out))
    # Merge DFA states accepting the same suffix language.
    groups=[0]*len(result)
    while True:
        unique={}
        new=[]
        for ok,trans in result:
            signature=(ok,tuple((k,v,groups[j]) for k,v,j in trans))
            new.append(unique.setdefault(signature,len(unique)))
        if groups==new:return list(unique)
        groups=new

for name,t in types.items():
    ns=uris.get(name.split(':')[0])
    base=bases.get((ns,t.get('BaseClass')),{})
    num=ids[name]
    if t.get('Part') or name.endswith('/w:styles'):rows.append('R '+name.split('/')[-1]+' '+num)
    attrs=[]
    for a in base.get('Attributes',[])+t.get('Attributes',[]):
        key=a['QName']
        kind=a.get('Type','').replace('Value','')
        check={'UInt32':'U','UInt16':'H','Byte':'B','Int32':'I','Int64':'L','Boolean':'T','OnOff':'O','Double':'D','DateTime':'DT','Base64Binary':'64','Int16':'I~>-32768~<32767','SByte':'I~>-128~<127'}.get(kind,'-')
        if kind == 'String':
            facets=[v for v in a.get('Validators',[]) if v['Name']=='StringValidator']
            if len(facets)==1 and facets[0].get('IsInitialVersion') and 'UnionId' not in facets[0]:
                sizes={x.get('Name'):x['Value'] for x in facets[0].get('Arguments',[])
                       if x.get('Name') in ('MinLength','MaxLength','Length')}
                if sizes:
                    lower=sizes.get('Length',sizes.get('MinLength','0'))
                    upper=sizes.get('Length',sizes.get('MaxLength','4294967295'))
                    check='S'+lower+':'+upper
        if kind == 'HexBinary':
            widths={arg['Value'] for v in a.get('Validators',[]) if v['Name']=='StringValidator'
                    for arg in v.get('Arguments',[]) if arg.get('Name')=='Length'}
            check='X'+(next(iter(widths)) if len(widths)==1 else '')
        if kind == 'Integer': check='Z'
        if kind == 'UInt64': check='Q'
        if a.get('Type','').startswith('EnumValue<'):
            values=enums.get((ns,a['Type'].split('.')[-1].rstrip('>')),[])
            if values and all(v and not any(c in v for c in ' ,|\\\n"') for v in values):
                check='='+','.join(values)
        if check in ('U','H','B','I','L') and key.startswith(':'):
            for bound in limits[name.split('/')[-1],key[1:]]:
                check+='~'+bound
        req=any(v['Name']=='RequiredValidator' for v in a.get('Validators',[]))
        if req or check!='-':attrs.append(key+'|'+check+('!' if req else ''))
    if attrs:rows.append('A '+num+' '+' '.join(attrs))
    part=t.get('Particle',base.get('Particle'))
    if not part:
        if t.get('Children'):part={'Kind':'Choice','Items':t['Children'],'Occurs':[{}]}
        else:continue
    dfa=compile_particle(part)
    for i,(ok,trans) in enumerate(dfa):
        rows.append('S '+num+'.'+str(i)+' '+('1' if ok else '0')+''.join(' '+k+'|'+v+'|'+str(j) for k,v,j in trans))
out=Path('schema_data.blood')
out.write_text('// Generated by tools/openxml/generate.py. See tools/openxml/LICENSE.\nnamespace office_blood.schema\n\nconst RULES: str = r#"'+ '\n'.join(rows)+'"#\n')
print(len(types),len(rows),out.stat().st_size)
