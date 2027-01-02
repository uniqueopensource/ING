'use strict';
const vscode = require('vscode');
const {inspectJson, readSelected, planOutput} = require('./inspect');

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

function planItems(tasks) {
  const items = [];
  const text = s => s.replace(/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/g, ' ').replaceAll('$(', '\\$(');
  for (const status of ['redo', 'review', 'reuse']) {
    const group = tasks.filter(task => task.status === status);
    if (!group.length) continue;
    const label = status[0].toUpperCase() + status.slice(1);
    items.push({label: label + ' (' + group.length + ')', kind: vscode.QuickPickItemKind.Separator});
    for (const {id, title, artifact, reasons} of group) {
      if (![id, title, artifact].every(s => typeof s === 'string' && s.length) ||
          !Array.isArray(reasons) || !reasons.length || !reasons.every(r => typeof r === 'string')) {
        throw new Error('Invalid plan task.');
      }
      items.push({
        label: text(id + ' - ' + title), description: text(artifact),
        detail: text(reasons.join(' / ')), artifact
      });
    }
  }
  return items;
}

async function showPlan() {
  const doc = vscode.window.activeTextEditor?.document;
  let items;
  try {
    if (!doc || doc.isDirty || doc.isUntitled) throw new Error('Choose a saved plan.');
    const plan = inspectJson(await readSelected(doc.uri));
    if (plan.kind !== 'Plan') throw new Error('Expected a plan.');
    items = planItems(plan.tasks);
  } catch {
    void vscode.window.showErrorMessage('Open a saved local ING plan with task details. The file must be 1 MiB or smaller.');
    return;
  }
  const selected = await vscode.window.showQuickPick(items, {
    title: 'ING plan tasks (reported results)',
    placeHolder: 'Select a task to open its output relative to the plan folder',
    matchOnDescription: true, matchOnDetail: true
  });
  if (!selected) return;
  try {
    const output = await planOutput(doc.uri.fsPath, selected.artifact);
    await vscode.window.showTextDocument(vscode.Uri.file(output));
  } catch {
    void vscode.window.showErrorMessage('ING could not open this output. Choose a regular file inside the plan folder without symbolic links.');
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
  context.subscriptions.push(vscode.commands.registerCommand('uniqueoss.ing.showPlan', showPlan));
}
function deactivate() {}
module.exports = {activate, deactivate};
