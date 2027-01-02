'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const Module=require('node:module');
const fs=require('node:fs/promises');
const path=require('node:path');
test('manual commands only; cancellation and dirty editor do not inspect files',async()=>{
  const messages=[];
  let picked;
  let dialogs=0;
  const callbacks=new Map();
  const mock={
    commands:{registerCommand(id,fn){callbacks.set(id,fn);return {dispose(){}};}},
    window:{
      activeTextEditor: undefined,
      async showOpenDialog(opts){dialogs++;assert.equal(opts.canSelectMany,false);assert.equal(opts.canSelectFolders,false);return picked;},
      async showInformationMessage(m){messages.push({kind:'info',m});},
      async showErrorMessage(m){messages.push({kind:'error',m});}
    }
  };
  const old=Module._load;
  let extension;
  Module._load=function(name,...args){return name==='vscode'?mock:old.call(this,name,...args);};
  try { extension=require('../src/extension'); } finally {Module._load=old;}
  const c={subscriptions:[]};
  extension.activate(c);
  assert.deepEqual([...callbacks.keys()],['uniqueoss.ing.inspectEvidence','uniqueoss.ing.inspectActive','uniqueoss.ing.showPlan']);
  const manifest=require('../package.json');
  assert.ok(manifest.activationEvents.includes('onCommand:uniqueoss.ing.showPlan'));
  assert.ok(manifest.contributes.commands.some(c=>c.command==='uniqueoss.ing.showPlan'));
  assert.equal(dialogs,0); assert.equal(c.subscriptions.length,3);
  const pick=callbacks.get('uniqueoss.ing.inspectEvidence');
  const active=callbacks.get('uniqueoss.ing.inspectActive');
  assert.deepEqual(await pick(),{ok:false,reason:'cancelled'});assert.equal(dialogs,1);assert.equal(messages.length,0);
  picked=[{scheme:'https',fsPath:'/x.json'}];assert.equal((await pick()).ok,false);assert.equal(messages.pop().kind,'error');
  assert.equal((await active()).reason,'no-active-saved-file');messages.pop();
  const dir=await fs.mkdtemp(path.join(__dirname,'activation-'));
  try {
    const file=path.join(dir,'chosen.ing');
    const raw=Buffer.from('{"format":"ing/1","sources":[],"requirements":[],"tasks":[{}]}');
    await fs.writeFile(file,raw);
    const uri={scheme:'file',authority:'',fsPath:file};
    picked=[uri]; assert.deepEqual(await pick(),{ok:true,kind:'Manifest'});
    assert.match(messages.pop().m,/Summary only/);
    mock.window.activeTextEditor={document:{uri,isDirty:true,isUntitled:false}};
    assert.equal((await active()).reason,'no-active-saved-file');messages.pop();
    mock.window.activeTextEditor.document.isDirty=false;
    assert.deepEqual(await active(),{ok:true,kind:'Manifest'});
    const m=messages.pop(); assert.equal(m.kind,'info'); assert.doesNotMatch(m.m,/chosen\.ing/);
    assert.deepEqual(await fs.readFile(file),raw);
    const showPlan=callbacks.get('uniqueoss.ing.showPlan');
    await showPlan(); // active manifest
    assert.equal(messages.pop().kind,'error');
    const opened=[];
    mock.QuickPickItemKind={Separator:-1};
    mock.Uri={file:fsPath=>({scheme:'file',fsPath})};
    mock.window.showTextDocument=async target=>opened.push(target.fsPath);
    const task=(id,status,artifact)=>({id,title:'Build '+id,status,artifact,reasons:['Changed input','Check output']});
    const plan={format:'ing-plan/1',counts:{redo:1,review:1,reuse:1},tasks:[
      task('a','reuse','out/a.txt'),task('b','redo','missing.txt'),task('c','review','../outside')
    ]};
    let select;
    mock.window.showQuickPick=async items=>{
      assert.deepEqual(items.filter(t=>t.kind===-1).map(t=>t.label),['Redo (1)','Review (1)','Reuse (1)']);
      assert.deepEqual(items.filter(t=>!t.kind).map(t=>t.label),['b - Build b','c - Build c','a - Build a']);
      assert.match(items[1].detail,/Changed input.*Check output/);
      return items[select];
    };
    await fs.writeFile(file,JSON.stringify({...plan,tasks:[{status:'redo'}]}));
    await showPlan();
    assert.equal(messages.pop().kind,'error');
    await fs.writeFile(file,JSON.stringify(plan));
    await fs.mkdir(path.join(dir,'out'));
    const output=path.join(dir,'out','a.txt');
    await fs.writeFile(output,'result');
    mock.window.activeTextEditor.document.isDirty=true;
    await showPlan(uri);
    assert.equal(messages.pop().kind,'error');
    mock.window.activeTextEditor.document.isDirty=false;
    await showPlan(); // cancelled
    for (select of [1,3]) {
      await showPlan();
      const error=messages.pop();
      assert.equal(error.kind,'error');
      assert.doesNotMatch(error.m,/outside|missing/);
    }
    assert.deepEqual(opened,[]);
    select=5;
    await showPlan({scheme:'file',fsPath:'ignored.json'});
    assert.deepEqual(opened,[output]);
    assert.deepEqual(JSON.parse(await fs.readFile(file,'utf8')),plan);
  } finally { await fs.rm(dir,{recursive:true,force:true}); }
});
