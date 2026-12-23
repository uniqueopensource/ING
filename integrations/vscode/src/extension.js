'use strict';
const vscode = require('vscode');
const {inspectJson, readSelected} = require('./inspect');

async function inspectUri(uri) {
  try {
    const result = inspectJson(await readSelected(uri));
    // This is a local editor notification; do not wait for UI dismissal.
    void vscode.window.showInformationMessage(`ING ${result.kind}: ${result.message} Summary only; no evidence, checksum or authenticity verification.`);
    return {ok: true, kind: result.kind};
  } catch {
    // Do not disclose local paths or arbitrary file contents in errors.
    void vscode.window.showErrorMessage('ING could not inspect this file. Choose a regular local .ing or UTF-8 JSON file up to 1 MiB with a supported ING format.');
    return {ok: false, reason: 'unsupported-file'};
  }
}
function activate(context) {
  context.subscriptions.push(vscode.commands.registerCommand('uniqueoss.ing.inspectEvidence', async () => {
    const chosen = await vscode.window.showOpenDialog({
      canSelectFiles: true, canSelectFolders: false, canSelectMany: false,
      filters: { 'ING manifest or evidence': ['ing','json'] },
      openLabel: 'Inspect selected file',
      title: 'Choose one ING manifest, snapshot or plan'
    });
    if (!chosen || chosen.length !== 1) return {ok:false, reason:'cancelled'};
    return inspectUri(chosen[0]);
  }));
  // The caller must deliberately select a saved editor and invoke the command.
  // No supplied URI arguments, no document listeners, no automatic inspection.
  context.subscriptions.push(vscode.commands.registerCommand('uniqueoss.ing.inspectActive', async () => {
    const editor = vscode.window.activeTextEditor;
    if (!editor || editor.document.isDirty || editor.document.isUntitled || editor.document.uri.scheme !== 'file') {
      void vscode.window.showErrorMessage('ING requires an active, saved local .ing or JSON file. It will not save or modify documents.');
      return {ok: false, reason: 'no-active-saved-file'};
    }
    return inspectUri(editor.document.uri);
  }));
}
function deactivate() {}
module.exports = {activate, deactivate};
