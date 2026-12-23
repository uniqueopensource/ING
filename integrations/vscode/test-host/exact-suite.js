'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const path=require('node:path');
const os=require('node:os');
const vscode=require('vscode');
const base=require('./suite');
async function run(){
  assert.equal(vscode.version,'1.151.1');
  const ext=vscode.extensions.getExtension('uniqueoss.ing');assert.ok(ext);
  assert.equal(ext.packageJSON.version,'0.1.2');
  const installed=await fs.realpath(ext.extensionPath);
  const parent=await fs.realpath(process.env.ING_EXACT_EXTENSIONS_DIR);
  const rel=path.relative(parent,installed);
  assert.ok(rel && rel!=='..' && !rel.startsWith('..'+path.sep) && !path.isAbsolute(rel),'Expected installed extension in isolated directory, not development source.');
  await base.run();
  const root=await fs.mkdtemp(path.join(os.tmpdir(),'ing selected 数据 '));
  try{
    const manifest=path.join(root,'selected.ing'),plan=path.join(root,'separate.ing-plan.json');
    const original=JSON.stringify({format:'ing/1',project:'selection',requirements:[{id:'r1',text:'test'}],sources:[],
      tasks:[{id:'task1',requirements:['r1'],sources:[],depends_on:[],artifact:'not-read.txt',checks:[{kind:'nonempty'}]}]});
    const other=JSON.stringify({format:'ing-plan/1',tasks:[{status:'review'}],counts:{reuse:0,redo:0,review:1}});
    await fs.writeFile(manifest,original); await fs.writeFile(plan,other);
    await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(vscode.Uri.file(manifest)));
    // Public command does not accept caller-supplied file paths or URIs.
    assert.deepEqual(await vscode.commands.executeCommand('uniqueoss.ing.inspectActive',vscode.Uri.file(plan)),{ok:true,kind:'Manifest'});
    assert.equal(await fs.readFile(manifest,'utf8'),original);assert.equal(await fs.readFile(plan,'utf8'),other);
    await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(vscode.Uri.file(plan)));
    assert.deepEqual(await vscode.commands.executeCommand('uniqueoss.ing.inspectActive'),{ok:true,kind:'Plan'});
    assert.equal(await fs.readFile(plan,'utf8'),other);
    console.log('Published exact VSIX installed host PASS:',process.env.ING_EXACT_PLATFORM,'explicit selection and caller-supplied URI ignored.');
  } finally { await fs.rm(root,{recursive:true,force:true,maxRetries:4,retryDelay:300}); }
}
module.exports={run};
