'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const path=require('node:path');
const os=require('node:os');
const vscode=require('vscode');
async function waitFor(test,description) {
  for(let i=0;i<120;i++){
    if(await test()) return;
    await new Promise(r=>setTimeout(r,250));
  }
  throw new Error('Timed out waiting for '+description);
}
const errors=(uri)=>vscode.languages.getDiagnostics(uri).filter(d=>d.severity===vscode.DiagnosticSeverity.Error);
async function run(){
  const ext=vscode.extensions.getExtension('uniqueoss.ing');
  assert.ok(ext); await ext.activate();
  const commands=await vscode.commands.getCommands(true);
  assert.ok(commands.includes('uniqueoss.ing.inspectEvidence'));
  assert.ok(commands.includes('uniqueoss.ing.inspectActive'));
  // Exact published-host runner owns this disposable parent and removes it only
  // after the real editor process has exited. Standalone host tests still own their fixtures.
  const fixtureParent=process.env.ING_EXACT_FIXTURE_PARENT;
  const root=await fs.mkdtemp(path.join(fixtureParent||os.tmpdir(),'ing files – 数据 '));
  try {
    const sample={
      format:'ing/1', project:'editor',requirements:[{id:'r1',text:'test'}],sources:[],
      tasks:[{id:'task1',requirements:['r1'],sources:[],depends_on:[],artifact:'never-open.txt',checks:[{kind:'nonempty'}]}]
    };
    // File-path and graph references are intentionally not resolved.
    const file=path.join(root,'valid 工程.ing');
    const text=JSON.stringify(sample,null,2); await fs.writeFile(file,text);
    const doc=await vscode.workspace.openTextDocument(vscode.Uri.file(file));
    const editor=await vscode.window.showTextDocument(doc);
    assert.equal(doc.languageId,'json');
    // VS Code deliberately normalizes Windows URI drive letters; compare only
    // that drive-letter spelling after actual filesystem canonicalization.
    const canonical = async name => {
      const actual = await fs.realpath(name);
      return process.platform === 'win32' ? actual.replace(/^[A-Z]:/, drive => drive.toLowerCase()) : actual;
    };
    assert.equal(await canonical(editor.document.uri.fsPath),await canonical(file));
    const [selectedStat,expectedStat] = await Promise.all([
      fs.stat(editor.document.uri.fsPath,{bigint:true}),fs.stat(file,{bigint:true})
    ]);
    assert.equal(selectedStat.dev,expectedStat.dev);
    assert.equal(selectedStat.ino,expectedStat.ino);
    assert.deepEqual(await vscode.commands.executeCommand('uniqueoss.ing.inspectActive'),{ok:true,kind:'Manifest'});
    assert.equal(await fs.readFile(file,'utf8'),text);
    // Dirty content is rejected rather than inspecting/saving a stale disk copy.
    await editor.edit(builder=>builder.insert(new vscode.Position(0,0),' '));
    assert.equal(doc.isDirty,true);
    assert.deepEqual(await vscode.commands.executeCommand('uniqueoss.ing.inspectActive'),{ok:false,reason:'no-active-saved-file'});
    assert.equal(await fs.readFile(file,'utf8'),text);
    const wrong=path.join(root,'wrong.ing');
    await fs.writeFile(wrong,JSON.stringify({...sample,format:'wrong'}));
    const wrongDoc=await vscode.workspace.openTextDocument(vscode.Uri.file(wrong));
    await vscode.window.showTextDocument(wrongDoc);
    // The VS Code JSON language service defaults schema mismatch diagnostics to Warning,
    // distinct from syntax Error diagnostics. Still require the exact schema-value message.
    assert.equal(wrongDoc.languageId,'json');
    try {
      await waitFor(()=>vscode.languages.getDiagnostics(wrongDoc.uri).some(d=>
        [vscode.DiagnosticSeverity.Warning,vscode.DiagnosticSeverity.Error].includes(d.severity) &&
        /ing\/1|allowed values|must be equal/i.test(d.message)),'local manifest schema diagnostic');
    } catch (e) {
      console.error('Synthetic manifest diagnostics:',vscode.languages.getDiagnostics(wrongDoc.uri).map(d=>({severity:d.severity,message:d.message})));
      throw e;
    }
    assert.deepEqual(await vscode.commands.executeCommand('uniqueoss.ing.inspectActive'),{ok:false,reason:'unsupported-file'});
    const broken=path.join(root,'broken.ing');
    await fs.writeFile(broken,'{"format": ');
    const brokenDoc=await vscode.workspace.openTextDocument(vscode.Uri.file(broken));
    await vscode.window.showTextDocument(brokenDoc);
    await waitFor(()=>errors(brokenDoc.uri).length>0,'JSON syntax diagnostic');
    const large=path.join(root,'large.ing');
    await fs.writeFile(large,Buffer.alloc(1024*1024+1,32));
    const largeDoc=await vscode.workspace.openTextDocument(vscode.Uri.file(large));
    await vscode.window.showTextDocument(largeDoc);
    assert.deepEqual(await vscode.commands.executeCommand('uniqueoss.ing.inspectActive'),{ok:false,reason:'unsupported-file'});
    const untitled=await vscode.workspace.openTextDocument({content: text, language:'json'});
    await vscode.window.showTextDocument(untitled);
    assert.deepEqual(await vscode.commands.executeCommand('uniqueoss.ing.inspectActive'),{ok:false,reason:'no-active-saved-file'});
    console.log('ING real editor host PASS: registered commands, actual active selection invocation, Unicode path, local JSON language/schema diagnostic, malformed/oversized/unsaved rejection and unchanged disk bytes.');
  } finally {
    if (!fixtureParent) await fs.rm(root,{recursive:true,force:true,maxRetries:8,retryDelay:250});
  }
}
module.exports={run};
