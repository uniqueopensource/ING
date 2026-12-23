'use strict';
const fs=require('node:fs/promises');
const path=require('node:path');
const os=require('node:os');
async function main() {
  const {runTests}=await import('@vscode/test-electron');
  const root=await fs.mkdtemp(path.join(os.tmpdir(),'ing-editor-test-'));
  try {
    const user=path.join(root,'editor-data','User');
    await fs.mkdir(user,{recursive:true});
    await fs.mkdir(path.join(root,'extensions'),{recursive:true});
    await fs.writeFile(path.join(user,'settings.json'),JSON.stringify({
      'telemetry.telemetryLevel':'off',
      'chat.disableAIFeatures':true,
      'update.mode':'none',
      'extensions.autoCheckUpdates':false,
      'extensions.autoUpdate':false,
      'json.schemaDownload.enable':false,
      'workbench.startupEditor':'none'
    }));
    await runTests({
      version:'1.151.1',
      extensionDevelopmentPath:path.resolve(__dirname,'..'),
      extensionTestsPath:path.resolve(__dirname,'suite.js'),
      launchArgs:['--skip-welcome','--skip-release-notes','--disable-extensions',
        '--user-data-dir',path.join(root,'editor-data'),'--extensions-dir',path.join(root,'extensions')]
    });
  } finally { await fs.rm(root,{recursive:true,force:true}); }
}
main().catch(e=>{ console.error(e); process.exitCode=1; });
