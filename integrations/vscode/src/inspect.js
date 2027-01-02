'use strict';
const fs = require('node:fs/promises');
const { constants } = require('node:fs');
const path = require('node:path');
const { TextDecoder } = require('node:util');

const MAX_BYTES = 1024 * 1024;
const MAX_RECORDS = 5000;
const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const record = (o) => o !== null && typeof o === 'object' && !Array.isArray(o);

function boundedArray(x) {
  if (!Array.isArray(x) || x.length > MAX_RECORDS) throw new Error('Expected a bounded array.');
  return x;
}
function statuses(items, allowed) {
  const counts = Object.fromEntries(allowed.map((key) => [key, 0]));
  for (const item of items) {
    if (!record(item) || typeof item.status !== 'string' || !own(counts, item.status)) {
      throw new Error('Invalid task status.');
    }
    counts[item.status]++;
  }
  return counts;
}
function inspectJson(bytes) {
  if (!(bytes instanceof Uint8Array) || bytes.byteLength > MAX_BYTES) {
    throw new Error('The selected file exceeds the 1 MiB inspection limit.');
  }
  let d;
  try {
    d = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(bytes));
  } catch {
    throw new Error('The selected file is not valid UTF-8 JSON.');
  }
  if (!record(d)) throw new Error('Expected an ING JSON object.');
  switch (d.format) {
    case 'ing/1': {
      const r = boundedArray(d.requirements), s = boundedArray(d.sources), t = boundedArray(d.tasks);
      if (!t.length) throw new Error('The manifest has no declared tasks.');
      return {kind: 'Manifest', message: `Declares ${r.length} requirements, ${s.length} sources and ${t.length} tasks.`};
    }
    case 'ing-snapshot/1': {
      if (!record(d.sources) || !record(d.tasks)) throw new Error('Invalid snapshot shape.');
      const sources = Object.keys(d.sources), tasks = Object.values(d.tasks);
      if (sources.length > MAX_RECORDS || tasks.length > MAX_RECORDS) throw new Error('Snapshot exceeds the inspection record limit.');
      const c = statuses(tasks, ['verified', 'unverified']);
      return {kind: 'Snapshot', message: `${sources.length} sources; reported verified ${c.verified}, unverified ${c.unverified} tasks.`};
    }
    case 'ing-plan/1': {
      const tasks = boundedArray(d.tasks);
      if (!tasks.length || !record(d.counts)) throw new Error('Invalid plan shape.');
      const c = statuses(tasks, ['reuse', 'redo', 'review']);
      const matches = Object.keys(c).every(k => own(d.counts,k) && Number.isSafeInteger(d.counts[k]) && d.counts[k] === c[k]);
      return {kind: 'Plan', tasks, message: `Reported task statuses: reuse ${c.reuse}, redo ${c.redo}, review ${c.review}.${matches ? '' : ' Warning: declared counts disagree with task statuses.'}`};
    }
    default: throw new Error('Unsupported ING format. Choose an ING manifest, snapshot or plan.');
  }
}

async function readSelected(uri) {
  if (!uri || uri.scheme !== 'file' || uri.authority || typeof uri.fsPath !== 'string' || !path.isAbsolute(uri.fsPath) || /^[\\\\/]{2}/.test(uri.fsPath)) {
    throw new Error('Choose a local file, not a virtual or remote URI.');
  }
  if (!/\.(ing|json)$/i.test(uri.fsPath)) throw new Error('Choose an .ing or .json file.');
  const selected = await fs.lstat(uri.fsPath);
  if (!selected.isFile() || selected.isSymbolicLink() || selected.size > MAX_BYTES) {
    throw new Error('Choose a regular file no larger than 1 MiB (not a symbolic link).');
  }
  const flags = constants.O_RDONLY | (constants.O_NOFOLLOW || 0);
  const fd = await fs.open(uri.fsPath, flags);
  try {
    const st = await fd.stat();
    if (!st.isFile() || st.size > MAX_BYTES || st.ino !== selected.ino || st.dev !== selected.dev) {
      throw new Error('The selected file changed or is not a supported regular file.');
    }
    const b = Buffer.alloc(MAX_BYTES + 1);
    let n = 0;
    while (n < b.length) {
      const part = await fd.read(b, n, b.length - n, null);
      if (!part.bytesRead) break;
      n += part.bytesRead;
    }
    if (n > MAX_BYTES) throw new Error('The selected file exceeds the 1 MiB inspection limit.');
    return b.subarray(0,n);
  } finally {
    await fd.close();
  }
}

// ING paths are relative POSIX paths. Never use a document-supplied URI or root.
async function planOutput(plan, artifact) {
  if (typeof artifact !== 'string' || artifact.length > 512 || artifact !== artifact.normalize('NFC')) {
    throw new Error('Invalid artifact.');
  }
  const parts = artifact.split('/');
  const reserved = /^(con|prn|aux|nul|conin\$|conout\$|(?:com|lpt)[1-9\u00b9\u00b2\u00b3])$/i;
  if (parts.some(p => !p || /[. ]$|[\\:<>|"*?\x00-\x1f]/.test(p) ||
      reserved.test(p.split('.')[0].trimEnd()) || Buffer.byteLength(p) > 255)) {
    throw new Error('Invalid artifact path.');
  }
  let file = path.dirname(plan);
  for (const [i, part] of parts.entries()) {
    file = path.join(file, part);
    const st = await fs.lstat(file);
    if (st.isSymbolicLink() || !(i === parts.length - 1 ? st.isFile() : st.isDirectory())) {
      throw new Error('Expected a regular local artifact.');
    }
  }
  return file;
}
module.exports = {inspectJson, readSelected, planOutput, MAX_BYTES};
