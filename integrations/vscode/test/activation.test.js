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
  assert.deepEqual([...callbacks.keys()],['uniqueoss.ing.inspectEvidence','uniqueoss.ing.inspectActive']);
  assert.equal(dialogs,0); assert.equal(c.subscriptions.length,2);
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
  } finally { await fs.rm(dir,{recursive:true,force:true}); }
});
