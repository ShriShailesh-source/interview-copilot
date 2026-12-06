import { app, BrowserWindow } from 'electron';
import { spawn, ChildProcess } from 'node:child_process';
import path from 'node:path';
import fs from 'node:fs';
import os from 'node:os';
let backend: ChildProcess | undefined;
// The dev build writes main.js to <repo>/dist-electron, so the repo root is one level up.
const root = path.resolve(__dirname, '..');
function startBackend() {
  const venvPython = path.join(root, '.venv', 'Scripts', 'python.exe');
  const python = process.env.INTERVIEW_COPILOT_PYTHON || (fs.existsSync(venvPython) ? venvPython : 'python');
  const appData = path.join(app.getPath('appData'), 'InterviewCopilot'); fs.mkdirSync(appData, { recursive: true });
  backend = spawn(python, ['-m', 'uvicorn', 'app.main:app', '--app-dir', path.join(root, 'backend'), '--host', '127.0.0.1', '--port', '8765'], {
    cwd: root, windowsHide: true, env: { ...process.env, INTERVIEW_COPILOT_DATA: appData, PYTHONPATH: path.join(root, 'backend') }, stdio: 'inherit'
  });
  backend.on('error', error => console.error(`Could not start the backend with ${python}:`, error));
  backend.on('exit', code => { if (code) console.error(`Backend exited with code ${code}.`); });
}
function createWindow() {
  const win = new BrowserWindow({ width: 1440, height: 920, minWidth: 980, minHeight: 680, backgroundColor: '#111116', title: 'Interview Copilot', webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true } });
  void win.loadURL('http://127.0.0.1:5173');
}
app.whenReady().then(() => { if (os.platform() === 'win32') startBackend(); createWindow(); });
app.on('before-quit', () => { backend?.kill(); });
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
