const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '..');
const modules = path.join(root, 'node_modules');
const nativeRollup = path.join(modules, 'rollup');
const wasmRollup = path.join(modules, '@rollup', 'wasm-node');

if (path.resolve(nativeRollup) !== path.join(root, 'node_modules', 'rollup')) {
  throw new Error('Unexpected Rollup installation path.');
}
if (!fs.existsSync(path.join(wasmRollup, 'dist', 'wasm-node', 'bindings_wasm_bg.wasm'))) {
  throw new Error('Rollup WASM package is missing. Run npm install first.');
}

fs.cpSync(path.join(wasmRollup, 'dist'), path.join(nativeRollup, 'dist'), { recursive: true, force: true });
fs.copyFileSync(path.join(wasmRollup, 'package.json'), path.join(nativeRollup, 'package.json'));
