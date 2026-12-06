const { spawn } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const root = path.resolve(__dirname, '..');
const venvPython = path.join(root, '.venv', 'Scripts', 'python.exe');
const python = process.env.INTERVIEW_COPILOT_PYTHON || (fs.existsSync(venvPython) ? venvPython : 'python');
const dataDir = process.env.INTERVIEW_COPILOT_DATA || path.join(process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming'), 'InterviewCopilot');
fs.mkdirSync(dataDir, { recursive: true });

const backend = spawn(python, [
  '-m', 'uvicorn', 'app.main:app', '--app-dir', path.join(root, 'backend'),
  '--host', '127.0.0.1', '--port', '8765'
], {
  cwd: root,
  env: { ...process.env, INTERVIEW_COPILOT_DATA: dataDir },
  stdio: 'inherit',
  windowsHide: true
});

backend.on('error', error => {
  console.error(`Could not start backend with ${python}: ${error.message}`);
  process.exitCode = 1;
});
backend.on('exit', code => { process.exitCode = code ?? 1; });
for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => backend.kill());
