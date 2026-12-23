'use strict';
const fs=require('node:fs/promises');
const path=require('node:path');
const os=require('node:os');
const crypto=require('node:crypto');
const assert=require('node:assert/strict');

const SHA='12622d700c3d24635d500f417759c9310918d4b8d46eb73665821890189193d0';
const VERSION='1.151.1';
const URL='https://github.com/uniqueopensource/ING/releases/download/v0.1.2/ING-0.1.2-vscode.vsix';
const platforms={
  'linux-x64':['linux','x64'], 'linux-arm64':['linux','arm64'],
  'win32-x64-archive':['win32','x64'], 'win32-arm64-archive':['win32','arm64'],
  'darwin':['darwin','x64'], 'darwin-arm64':['darwin','arm64']
};
async function main(){
  const {downloadAndUnzipVSCode,runVSCodeCommand,runTests}=await import('@vscode/test-electron');
  const target=process.env.ING_VSCODE_PLATFORM;
  assert.ok(Object.hasOwn(platforms,target),'Choose an explicit official editor platform');
  assert.deepEqual([process.platform,process.arch],platforms[target],'Native host must match requested editor platform');
  const root=await fs.mkdtemp(path.join(process.env.RUNNER_TEMP||os.tmpdir(),'ing-exact-vsix-'));
  try{
    // The official Windows Code CLI is a batch wrapper. Only fixed local paths,
    // never external input or arbitrary shell arguments, reach that CLI.
    if(process.platform==='win32') assert.match(root,/^[A-Za-z]:[\\A-Za-z0-9._-]+$/);
    const vsix=path.join(root,'ING-0.1.2-vscode.vsix');
    const response=await fetch(URL,{signal:AbortSignal.timeout(60000)});
    assert.equal(response.status,200);
    const data=Buffer.from(await response.arrayBuffer());
    assert.equal(data.length,31279);
    assert.equal(crypto.createHash('sha256').update(data).digest('hex'),SHA,'Published VSIX hash mismatch');
    await fs.writeFile(vsix,data);
    const editorData=path.join(root,'editor-data'),user=path.join(editorData,'User'),extensions=path.join(root,'extensions');
    const harness=path.join(root,'local-harness');
    await fs.mkdir(user,{recursive:true});
    await fs.mkdir(extensions,{recursive:true});
    await fs.mkdir(harness,{recursive:true});
    await fs.writeFile(path.join(harness,'package.json'),JSON.stringify({
      name:'ing-vsix-local-host-test',version:'0.0.0',publisher:'local-qualification',
      engines:{vscode:'^1.85.0'},main:'./noop.js',activationEvents:[]
    }));
    await fs.writeFile(path.join(harness,'noop.js'),'module.exports={activate(){},deactivate(){}};\n');
    await fs.writeFile(path.join(user,'settings.json'),JSON.stringify({
      'telemetry.telemetryLevel':'off','chat.disableAIFeatures':true,'update.mode':'none',
      'extensions.autoCheckUpdates':false,'extensions.autoUpdate':false,'json.schemaDownload.enable':false,
      'workbench.startupEditor':'none','security.workspace.trust.enabled':true
    }));
    const download={version:VERSION,platform:target,cachePath:path.join(root,'editor')};
    const executable=await downloadAndUnzipVSCode(download);
    const profile=['--user-data-dir='+editorData,'--extensions-dir='+extensions];
    await runVSCodeCommand([...profile,'--install-extension',vsix],download);
    const list=await runVSCodeCommand([...profile,'--list-extensions','--show-versions'],download);
    assert.ok(list.stdout.split(/\r?\n/).some(s=>s.trim().toLowerCase()==='uniqueoss.ing@0.1.2'),'Installed exact ING extension not found');
    await runTests({
      vscodeExecutablePath:executable,platform:target,extensionDevelopmentPath:harness,
      extensionTestsPath:path.resolve(__dirname,'exact-suite.js'),
      extensionTestsEnv:{ING_EXACT_EXTENSIONS_DIR:extensions,ING_EXACT_PLATFORM:target,ING_EXACT_FIXTURE_PARENT:root},
      enableWorkspaceTrust:true,
      launchArgs:['--skip-welcome','--skip-release-notes',...profile]
    });
    const out=path.resolve(__dirname,'../artifacts');
    await fs.mkdir(out,{recursive:true});
    await fs.writeFile(path.join(out,'EXACT-VSIX-QUALIFICATION.json'),JSON.stringify({
      status:'PASS',artifactUrl:URL,artifactSha256:SHA,artifactSizeBytes:data.length,
      editorVersion:VERSION,officialPlatform:target,hostPlatform:process.platform,hostArchitecture:process.arch,
      verified:'Actual installed published VSIX in isolated profile, selected local Unicode saved files, real commands, local JSON schema and syntax diagnostics, dirty/untitled/malformed/oversized rejection, explicit argument isolation, unchanged disk bytes.',
      limits:['Explicit native file picker UI not exercised in host tests (mock unit tests cover picker).','No marketplace compatibility or publisher permission claim.','No OS-level network isolation attestation; extension has no outbound network code; editor remote schema/AI/telemetry disabled in test profile.','No new package, version or release generated.']
    },null,2)+'\n');
    await fs.writeFile(path.join(out,'SHA256SUMS'),SHA+'  ING-0.1.2-vscode.vsix\n');
  } finally {
    await fs.rm(root,{recursive:true,force:true,maxRetries:10,retryDelay:300});
  }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
