'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {inspectJson, readSelected, planOutput, MAX_BYTES} = require('../src/inspect');
const fs = require('node:fs/promises');
const path = require('node:path');
const os = require('node:os');
const enc = obj => Buffer.from(JSON.stringify(obj), 'utf8');
test('manifest summary ignores artifact paths', () => {
  assert.equal(inspectJson(enc({format:'ing/1',requirements:[{}],sources:[{}],tasks:[{artifact:'../../outside'}]})).message,
    'Declares 1 requirements, 1 sources and 1 tasks.');
});
test('plan summaries tally statuses and flag inconsistent counts', () => {
  const d = {format:'ing-plan/1',tasks:[{status:'reuse'},{status:'redo'},{status:'review'}],counts:{reuse:1,redo:1,review:1}};
  assert.match(inspectJson(enc(d)).message,/reuse 1, redo 1, review 1/);
  d.counts.reuse = 42;
  assert.match(inspectJson(enc(d)).message,/Warning:/);
});
test('snapshot says reported, not verified by extension', () => {
  assert.match(inspectJson(enc({format:'ing-snapshot/1',sources:{a:{}},tasks:{a:{status:'verified'},b:{status:'unverified'}}})).message,/reported verified 1, unverified 1/);
});
test('reject unknown/malformed/oversized/unsupported status', () => {
  for (const b of [Buffer.from('{'), Buffer.from([0xff]), Buffer.alloc(MAX_BYTES+1), enc({format:'other'}), enc({format:'ing-plan/1',tasks:[{status:'__proto__'}],counts:{}}), enc({format:'ing/1',requirements:[],sources:[],tasks:[]})]) assert.throws(()=>inspectJson(b));
});
test('plan outputs must be regular files under the plan folder without links', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(),'ing-plan-'));
  try {
    const plan = path.join(root,'saved.json');
    await fs.mkdir(path.join(root,'build'));
    const output = path.join(root,'build','result.txt');
    await fs.writeFile(output,'text');
    assert.equal(await planOutput(plan,'build/result.txt'),output);
    for (const bad of [null, '', output, '../file', 'build', 'build//result.txt', 'C:/x',
      'build/./result.txt', 'build\\result.txt', 'file:stream', 'CON.txt', 'build/missing']) {
      await assert.rejects(planOutput(plan,bad));
    }
    await fs.symlink(path.join(root,'build'),path.join(root,'alias'),'junction');
    await assert.rejects(planOutput(plan,'alias/result.txt'));
  } finally { await fs.rm(root,{recursive:true,force:true}); }
});
test('reject remote and missing URI before filesystem access', async () => {
  for (const uri of [null,{scheme:'https',fsPath:'/tmp/file.json'},{scheme:'file',authority:'host',fsPath:'/tmp/file.json'},{scheme:'file',fsPath:'relative.json'}]) await assert.rejects(readSelected(uri));
});
test('read only explicit local regular file; reject symlink and oversized data', async () => {
  const root = await fs.mkdtemp(path.join(__dirname,'temp-'));
  try {
    const f = path.join(root,'manifest 数据.ing');
    const body = enc({format:'ing/1',requirements:[],sources:[],tasks:[{}]});
    await fs.writeFile(f,body);
    assert.deepEqual(await readSelected({scheme:'file',authority:'',fsPath:f}),body);
    assert.deepEqual(await fs.readFile(f),body);
    const link=path.join(root,'linked.json');
    if (os.platform() !== 'win32') {
      await fs.symlink(f,link);
      await assert.rejects(readSelected({scheme:'file',authority:'',fsPath:link}));
    }
    const large=path.join(root,'large.json');
    await fs.writeFile(large,Buffer.alloc(MAX_BYTES+1));
    await assert.rejects(readSelected({scheme:'file',authority:'',fsPath:large}));
    await assert.rejects(readSelected({scheme:'file',authority:'',fsPath:root}));
  } finally {
    await fs.rm(root,{recursive:true,force:true});
  }
});
