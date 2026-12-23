"""Independent acceptance case for installed ING and SheetReview, using fictional local data."""
import copy, hashlib, json, shutil, sys, time
from pathlib import Path
from importlib.metadata import version
from ing import capture, plan
from unique_sheetreview import scan
from openpyxl import load_workbook

root=Path(sys.argv[1])
root.mkdir()
base=root/'baseline'; selective=root/'selective'; full=root/'full'; blind=root/'incomplete'; missing=root/'missing'
base.mkdir()
def dump(location,filename,obj):
    (location/filename).write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n',encoding='utf-8')
(base/'orders.csv').write_text('OrderID,Date,Name\n101,04/05/2026, Alice\n101,2026-05-06,Bob\n,2026-05-07,Carol\n',encoding='utf-8')
(base/'inventory.csv').write_text('SKU,Quantity\nA,10\nB,20\n,1\n',encoding='utf-8')
dump(base,'toolchain.json',{'unique-sheetreview':version('unique-sheetreview'),'openpyxl':version('openpyxl'),'harness':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
def args_for(orders_unique):
    return {'orders':{'required':['OrderID'],'unique':['OrderID'] if orders_unique else []}, 'inventory':{'required':['SKU'],'unique':['SKU']}}
def manifest(orders_unique,complete=True):
    args=args_for(orders_unique)
    req=[{'id':x,'text':json.dumps(settings,sort_keys=True)} for x,settings in args.items()]
    req.append({'id':'combined','text':'Combine the two finding lists and identify source branches.'})
    sources=[{'id':x,'path':x+'.csv'} for x in ('orders','inventory')]+[{'id':'toolchain','path':'toolchain.json'}]
    tasks=[]
    for x in ('orders','inventory'):
        for suffix,artifact in [('findings',x+'.json'),('workbook',x+'.xlsx')]:
            tasks.append({'id':x+'-'+suffix,'requirements':[x] if complete else ([] if x=='orders' else [x]),'sources':[x,'toolchain'],'depends_on':[], 'artifact':artifact,'checks':[{'kind':'nonempty'}]})
    tasks.append({'id':'combined','requirements':['combined'],'sources':['toolchain'],'depends_on':['orders-findings','inventory-findings'],'artifact':'combined.json','checks':[{'kind':'nonempty'}]})
    return {'format':'ing/1','project':'sheetreview-acceptance','requirements':req,'sources':sources,'tasks':tasks}
def run(work,task,settings):
    if task=='combined':
        dump(work,'combined.json',{x:json.loads((work/(x+'.json')).read_text()) for x in ('orders','inventory')});return
    name,kind=task.split('-')
    r=scan(work/(name+'.csv'),**settings[name])
    if kind=='findings':
        dump(work,name+'.json',sorted([(f.severity,f.sheet,f.cell,f.code,f.message) for f in r.findings]))
    else:
        out=work/(name+'.xlsx')
        # Files only in the newly created test workspace.
        if out.exists(): out.unlink()
        r.save_review_copy(out)

ids=['orders-findings','orders-workbook','inventory-findings','inventory-workbook','combined']
def run_set(work,selected,orders_unique):
    start=time.perf_counter()
    for t in ids:
        if t in selected: run(work,t,args_for(orders_unique))
    return round((time.perf_counter()-start)*1000,3)
def rows(p):
    return {r['id']:r['status'] for r in p['tasks']}
def signature(path):
    b=load_workbook(path);return {s.title:[(c.coordinate,c.value,c.data_type,c.fill.patternType,c.fill.fgColor.type,str(c.fill.fgColor.value), c.comment.text if c.comment else None) for row in s.iter_rows() for c in row] for s in b.worksheets}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
run_set(base,ids,True)
before=json.loads((base/'orders.json').read_text())
assert sorted((x[2],x[3]) for x in before)==[('A2','unique'),('A3','unique'),('A4','required'),('B2','ambiguous_date'),('C2','whitespace')],before
old=manifest(True);new=manifest(False)
baseline=capture(old,base)
assert all(t['status']=='verified' for t in baseline['tasks'].values()),baseline
for branch in (selective,full,blind,missing):shutil.copytree(base,branch)
start=time.perf_counter();decision=plan(baseline,new,selective);plan_ms=round((time.perf_counter()-start)*1000,3)
expected={'orders-findings':'redo','orders-workbook':'redo','combined':'redo','inventory-findings':'reuse','inventory-workbook':'reuse'}
assert rows(decision)==expected,rows(decision)
inventory_before={name:digest(selective/name) for name in ('inventory.json','inventory.xlsx')}
selective_ms=run_set(selective,[k for k,v in expected.items() if v=='redo'],False)
full_ms=run_set(full,ids,False)
after=json.loads((full/'orders.json').read_text())
assert sorted((x[2],x[3]) for x in after)==[('A4','required'),('B2','ambiguous_date'),('C2','whitespace')],after
assert [x for x in before if x[3]!='unique']==after
for name in ('orders.json','inventory.json','combined.json'): assert (selective/name).read_bytes()==(full/name).read_bytes(),name
for name in ('orders.xlsx','inventory.xlsx'): assert signature(selective/name)==signature(full/name),name
assert inventory_before=={name:digest(selective/name) for name in inventory_before}
(missing/'orders.csv').rename(missing/'orders.csv.missing')
missing_plan=plan(baseline,new,missing)
assert rows(missing_plan)=={**expected,'orders-findings':'review','orders-workbook':'review','combined':'review'},rows(missing_plan)
incomplete=plan(capture(manifest(True,False),blind),manifest(False,False),blind)
assert rows(incomplete)['orders-findings']=='reuse' and (blind/'orders.json').read_bytes()!=(full/'orders.json').read_bytes()
result={'versions':{p:version(p) for p in ('uniqueoss-ing','unique-sheetreview','openpyxl')},'baseline_findings':len(before),'revised_findings':len(after),'plan':rows(decision),'json_and_workbook_semantics_match_full_rebuild':True,'inventory_bytes_unchanged':True,'missing_input':rows(missing_plan),'omitted_rule_link_limitation_demonstrated':True,'one_run_timing_ms':{'planning':plan_ms,'selective_work':selective_ms,'full_work':full_ms},'scope':'Installed packages, fictional CSV values, explicit local harness. No claim about arbitrary workflows or production time saved.'}
dump(root,'result.json',result);dump(root,'baseline.ing-snapshot.json',baseline);dump(root,'baseline.ing',old);dump(root,'revised.ing',new);dump(root,'decision.json',decision)
print(json.dumps(result,indent=2))
