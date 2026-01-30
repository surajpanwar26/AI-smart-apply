/**
 * AI Smart Apply - Electron Main Process
 * Desktop application with auto-update and extension support
 */

const { app, BrowserWindow, ipcMain, session, Tray, Menu, nativeImage, dialog, shell } = require('electron');
const { autoUpdater } = require('electron-updater');
const path = require('path');
const { spawn } = require('child_process');
const fs = require('fs');
const fsPromises = fs.promises;
const crypto = require('crypto');

// Keep references to prevent garbage collection
let mainWindow = null;
let tray = null;
let backendProcess = null;
let splashWindow = null;

// Configuration
const CONFIG = {
  backendPort: 8000,
  frontendPort: 5173,
  isDev: process.env.NODE_ENV === 'development',
  extensionsPath: path.join(app.getPath('userData'), 'extensions')
};

// ============== API KEY STORAGE HELPERS ==============
const API_KEY_FILENAME = 'api-keys.json';

function getApiKeyStorePath() {
  try {
    return path.join(app.getPath('userData'), API_KEY_FILENAME);
  } catch (error) {
    // Fallback to project root in unlikely cases where userData is unavailable
    return path.join(process.cwd(), API_KEY_FILENAME);
  }
}

async function ensureApiKeyStore() {
  const storePath = getApiKeyStorePath();
  try {
    await fsPromises.access(storePath, fs.constants.F_OK);
  } catch (_) {
    await fsPromises.mkdir(path.dirname(storePath), { recursive: true });
    await fsPromises.writeFile(storePath, JSON.stringify({}, null, 2), 'utf-8');
  }
  return storePath;
}

async function loadStoredApiKeys() {
  const storePath = await ensureApiKeyStore();
  try {
    const raw = await fsPromises.readFile(storePath, 'utf-8');
    const parsed = JSON.parse(raw || '{}');
    return sanitizeApiKeyMap(parsed);
  } catch (error) {
    console.error('Failed to read API key store:', error);
    return {};
  }
}

async function persistApiKeys(map) {
  const storePath = await ensureApiKeyStore();
  await fsPromises.writeFile(storePath, JSON.stringify(map, null, 2), 'utf-8');
  return map;
}

function sanitizeApiKeyMap(raw) {
  const result = {};
  if (!raw || typeof raw !== 'object') {
    return result;
  }

  for (const [provider, data] of Object.entries(raw)) {
    if (!data || typeof data !== 'object') continue;
    result[provider] = {
      provider,
      value: typeof data.value === 'string' ? data.value : '',
      metadata: typeof data.metadata === 'object' && data.metadata !== null ? data.metadata : {},
      status: data.status === 'valid' || data.status === 'invalid' ? data.status : 'unknown',
      message: typeof data.message === 'string' ? data.message : '',
      updatedAt: data.updatedAt || null,
      lastValidated: data.lastValidated || null,
      fingerprint: typeof data.fingerprint === 'string' ? data.fingerprint : null,
    };
  }

  return result;
}

function createFingerprint(value) {
  if (!value) return null;
  const hash = crypto.createHash('sha256').update(value).digest('hex');
  return hash.slice(-8);
}

async function upsertApiKey(provider, value, metadata = {}) {
  const current = await loadStoredApiKeys();
  current[provider] = {
    provider,
    value,
    metadata,
    status: 'unknown',
    message: '',
    updatedAt: new Date().toISOString(),
    lastValidated: null,
    fingerprint: createFingerprint(value),
  };
  await persistApiKeys(current);
  return current[provider];
}

async function deleteApiKey(provider) {
  const current = await loadStoredApiKeys();
  if (current[provider]) {
    delete current[provider];
    await persistApiKeys(current);
  }
  return true;
}

async function validateProviderConfig(provider, entry) {
  const fetch = (await import('node-fetch')).default;

  const timeout = (ms) => new Promise((_, reject) => setTimeout(() => reject(new Error('Timed out')), ms));

  async function requestWithTimeout(url, options = {}, ms = 8000) {
    return Promise.race([
      fetch(url, options),
      timeout(ms),
    ]);
  }

  try {
    switch (provider) {
      case 'openai': {
        if (!entry.value) throw new Error('API key not set');
        const response = await requestWithTimeout('https://api.openai.com/v1/models', {
          method: 'GET',
          headers: {
            Authorization: `Bearer ${entry.value}`,
            'Content-Type': 'application/json',
          },
        });
        if (!response.ok) {
          const text = await response.text();
          throw new Error(text || `OpenAI responded with status ${response.status}`);
        }
        const data = await response.json();
        const count = Array.isArray(data?.data) ? data.data.length : 0;
        return {
          status: 'valid',
          message: count ? `Connected (${count} models available)` : 'Connected',
        };
      }
      case 'anthropic': {
        if (!entry.value) throw new Error('API key not set');
        const response = await requestWithTimeout('https://api.anthropic.com/v1/models', {
          method: 'GET',
          headers: {
            'x-api-key': entry.value,
            'anthropic-version': '2023-06-01',
          },
        });
        if (!response.ok) {
          const text = await response.text();
          throw new Error(text || `Anthropic responded with status ${response.status}`);
        }
        const payload = await response.json();
        const info = Array.isArray(payload?.data) ? `${payload.data.length} models detected` : 'Connected';
        return {
          status: 'valid',
          message: info,
        };
      }
      case 'groq': {
        if (!entry.value) throw new Error('API key not set');
        const response = await requestWithTimeout('https://api.groq.com/openai/v1/models', {
          method: 'GET',
          headers: {
            Authorization: `Bearer ${entry.value}`,
          },
        });
        if (!response.ok) {
          const text = await response.text();
          throw new Error(text || `Groq responded with status ${response.status}`);
        }
        return {
          status: 'valid',
          message: 'Groq API reachable',
        };
      }
      case 'gemini': {
        if (!entry.value) throw new Error('API key not set');
        const response = await requestWithTimeout(`https://generativelanguage.googleapis.com/v1/models?key=${entry.value}`, {
          method: 'GET',
        });
        if (!response.ok) {
          const text = await response.text();
          throw new Error(text || `Gemini responded with status ${response.status}`);
        }
        const data = await response.json();
        const modelCount = Array.isArray(data?.models) ? data.models.length : 0;
        return {
          status: 'valid',
          message: modelCount ? `Connected (${modelCount} models available)` : 'Connected to Gemini',
        };
      }
      case 'ollama': {
        const baseUrl = entry.value || 'http://localhost:11434';
        const response = await requestWithTimeout(`${baseUrl.replace(/\/$/, '')}/api/tags`, {
          method: 'GET',
        });
        if (!response.ok) {
          const text = await response.text();
          throw new Error(text || `Ollama responded with status ${response.status}`);
        }
        const tags = await response.json();
        const modelCount = Array.isArray(tags?.models) ? tags.models.length : 0;
        return {
          status: 'valid',
          message: modelCount ? `Connected (${modelCount} models detected)` : 'Connected to Ollama',
        };
      }
      case 'serpapi': {
        if (!entry.value) throw new Error('API key not set');
        // Validate SerpAPI key with a simple test query
        const response = await requestWithTimeout(`https://serpapi.com/search?engine=google&q=test&api_key=${entry.value}&num=1`, {
          method: 'GET',
        });
        if (!response.ok) {
          const text = await response.text();
          if (response.status === 401 || response.status === 403) {
            throw new Error('Invalid SerpAPI key');
          }
          throw new Error(text || `SerpAPI responded with status ${response.status}`);
        }
        return {
          status: 'valid',
          message: 'SerpAPI key validated - Ready for job searches',
        };
      }
      default:
        if (!entry.value) throw new Error('Configuration missing');
        return {
          status: 'valid',
          message: 'Configuration saved',
        };
    }
  } catch (error) {
    return {
      status: 'invalid',
      message: error?.message || 'Unable to validate the provider',
    };
  }
}

// ============== SPLASH SCREEN ==============
function createSplashWindow() {
  splashWindow = new BrowserWindow({
    width: 400,
    height: 300,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    webPreferences: {
      nodeIntegration: true
    }
  });

  splashWindow.loadFile(path.join(__dirname, 'splash.html'));
  splashWindow.center();
}

// ============== MAIN WINDOW ==============
function createMainWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1000,
    minHeight: 700,
    show: false,
    title: 'AI Smart Apply',
    icon: path.join(__dirname, 'icon.png'),
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
      webSecurity: true
    }
  });

  // Load the app
  if (CONFIG.isDev) {
    // In dev mode, try to load frontend dev server
    const frontendUrl = `http://localhost:${CONFIG.frontendPort}`;
    mainWindow.loadURL(frontendUrl).catch(() => {
      // Fallback to built frontend if dev server not running
      const builtPath = path.join(__dirname, '../frontend/dist/index.html');
      if (fs.existsSync(builtPath)) {
        mainWindow.loadFile(builtPath);
      } else {
        mainWindow.loadFile(path.join(__dirname, 'fallback.html'));
      }
    });
    mainWindow.webContents.openDevTools();
  } else {
    // In production, load built frontend from resources
    const resourcePath = process.resourcesPath || path.join(__dirname, '..');
    const distPath = path.join(resourcePath, 'frontend/dist/index.html');
    const localDistPath = path.join(__dirname, '../frontend/dist/index.html');
    
    console.log('Resource path:', resourcePath);
    console.log('Checking dist path:', distPath, 'exists:', fs.existsSync(distPath));
    console.log('Checking local path:', localDistPath, 'exists:', fs.existsSync(localDistPath));
    
    if (fs.existsSync(distPath)) {
      console.log('Loading from resources:', distPath);
      mainWindow.loadFile(distPath);
    } else if (fs.existsSync(localDistPath)) {
      console.log('Loading from local:', localDistPath);
      mainWindow.loadFile(localDistPath);
    } else {
      console.log('Loading fallback');
      mainWindow.loadFile(path.join(__dirname, 'fallback.html'));
    }
  }

  // Handle page load errors
  mainWindow.webContents.on('did-fail-load', (event, errorCode, errorDescription) => {
    console.error('Page failed to load:', errorCode, errorDescription);
  });

  mainWindow.webContents.on('did-finish-load', () => {
    console.log('Page loaded successfully');
  });

  // Show window when ready
  mainWindow.once('ready-to-show', () => {
    if (splashWindow) {
      splashWindow.close();
      splashWindow = null;
    }
    mainWindow.show();
    mainWindow.focus();
  });

  // Handle close to tray
  mainWindow.on('close', (event) => {
    if (!app.isQuitting) {
      event.preventDefault();
      mainWindow.hide();
      return false;
    }
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

// ============== PYTHON BACKEND ==============
function startBackend() {
  return new Promise((resolve, reject) => {
    // Use system Python in both dev and production
    const pythonPath = 'python';
    
    // Determine script path based on environment
    let scriptPath;
    if (CONFIG.isDev) {
      scriptPath = path.join(__dirname, '../backend/manage.py');
    } else {
      // In production, backend is in resources
      const resourceBackendPath = path.join(process.resourcesPath, 'backend', 'manage.py');
      const localBackendPath = path.join(__dirname, '../backend/manage.py');
      scriptPath = fs.existsSync(resourceBackendPath) ? resourceBackendPath : localBackendPath;
    }

    const backendDir = path.dirname(scriptPath);
    console.log('Starting Python backend from:', scriptPath);
    console.log('Backend directory:', backendDir);

    // Check if manage.py exists
    if (!fs.existsSync(scriptPath)) {
      console.error('Backend script not found:', scriptPath);
      resolve(); // Continue anyway, API calls will fail gracefully
      return;
    }

    // Quote paths to handle spaces in directory names
    const quotedScriptPath = `"${scriptPath}"`;
    const command = `${pythonPath} ${quotedScriptPath} runserver ${CONFIG.backendPort.toString()} --noreload`;
    
    console.log('Running command:', command);

    backendProcess = spawn(command, [], {
      cwd: backendDir,
      env: { ...process.env, ELECTRON_APP: 'true' },
      shell: true
    });

    backendProcess.stdout.on('data', (data) => {
      console.log(`Backend: ${data}`);
      if (data.toString().includes('Starting') || data.toString().includes('running')) {
        resolve();
      }
    });

    backendProcess.stderr.on('data', (data) => {
      // Django outputs info to stderr
      console.log(`Backend: ${data}`);
      if (data.toString().includes('Starting development server')) {
        resolve();
      }
    });

    backendProcess.on('error', (err) => {
      console.error('Failed to start backend:', err);
      resolve(); // Continue anyway
    });

    // Resolve after timeout if no specific message
    setTimeout(resolve, 5000);
  });
}

function stopBackend() {
  if (backendProcess) {
    console.log('Stopping backend...');
    backendProcess.kill('SIGTERM');
    backendProcess = null;
  }
}

// ============== CHROME EXTENSION SUPPORT ==============
async function loadExtensions() {
  // Ensure extensions directory exists
  if (!fs.existsSync(CONFIG.extensionsPath)) {
    fs.mkdirSync(CONFIG.extensionsPath, { recursive: true });
  }

  // Load our bundled extension
  const bundledExtPath = CONFIG.isDev
    ? path.join(__dirname, '../extension')
    : path.join(process.resourcesPath, 'extension');

  if (fs.existsSync(bundledExtPath)) {
    try {
      await session.defaultSession.loadExtension(bundledExtPath, {
        allowFileAccess: true
      });
      console.log('Loaded bundled extension');
    } catch (err) {
      console.error('Failed to load bundled extension:', err);
    }
  }

  // Load user extensions from extensions folder
  const extDirs = fs.readdirSync(CONFIG.extensionsPath);
  for (const dir of extDirs) {
    const extPath = path.join(CONFIG.extensionsPath, dir);
    if (fs.statSync(extPath).isDirectory()) {
      try {
        await session.defaultSession.loadExtension(extPath, {
          allowFileAccess: true
        });
        console.log(`Loaded extension: ${dir}`);
      } catch (err) {
        console.error(`Failed to load extension ${dir}:`, err);
      }
    }
  }
}

// ============== AUTOMATION WINDOW (for extension tasks) ==============
let automationWindow = null;

function createAutomationWindow(url) {
  automationWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    show: CONFIG.isDev, // Show in dev mode for debugging
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'automation-preload.js'),
      partition: 'persist:automation' // Separate session for automation
    }
  });

  // Load extensions in automation session
  loadExtensionsForSession(session.fromPartition('persist:automation'));

  automationWindow.loadURL(url);
  return automationWindow;
}

async function loadExtensionsForSession(ses) {
  const bundledExtPath = CONFIG.isDev
    ? path.join(__dirname, '../extension')
    : path.join(process.resourcesPath, 'extension');

  if (fs.existsSync(bundledExtPath)) {
    try {
      await ses.loadExtension(bundledExtPath, { allowFileAccess: true });
    } catch (err) {
      console.error('Failed to load extension for automation:', err);
    }
  }
}

// ============== SYSTEM TRAY ==============
function createTray() {
  const iconPath = path.join(__dirname, 'icon.png');
  const icon = fs.existsSync(iconPath) 
    ? nativeImage.createFromPath(iconPath)
    : nativeImage.createEmpty();

  tray = new Tray(icon.resize({ width: 16, height: 16 }));

  const contextMenu = Menu.buildFromTemplate([
    { 
      label: 'Open AI Smart Apply', 
      click: () => {
        if (mainWindow) {
          mainWindow.show();
          mainWindow.focus();
        }
      }
    },
    { type: 'separator' },
    { 
      label: 'Check for Updates', 
      click: () => autoUpdater.checkForUpdatesAndNotify()
    },
    { type: 'separator' },
    { 
      label: 'Quit', 
      click: () => {
        app.isQuitting = true;
        app.quit();
      }
    }
  ]);

  tray.setToolTip('AI Smart Apply');
  tray.setContextMenu(contextMenu);

  tray.on('click', () => {
    if (mainWindow) {
      mainWindow.isVisible() ? mainWindow.hide() : mainWindow.show();
    }
  });
}

// ============== AUTO UPDATER ==============
function setupAutoUpdater() {
  autoUpdater.autoDownload = false;
  autoUpdater.autoInstallOnAppQuit = true;

  autoUpdater.on('checking-for-update', () => {
    console.log('Checking for updates...');
  });

  autoUpdater.on('update-available', (info) => {
    dialog.showMessageBox({
      type: 'info',
      title: 'Update Available',
      message: `Version ${info.version} is available. Download now?`,
      buttons: ['Download', 'Later']
    }).then((result) => {
      if (result.response === 0) {
        autoUpdater.downloadUpdate();
      }
    });
  });

  autoUpdater.on('update-not-available', () => {
    console.log('App is up to date');
  });

  autoUpdater.on('download-progress', (progress) => {
    if (mainWindow) {
      mainWindow.webContents.send('update-progress', progress.percent);
    }
  });

  autoUpdater.on('update-downloaded', () => {
    dialog.showMessageBox({
      type: 'info',
      title: 'Update Ready',
      message: 'Update downloaded. Restart to apply?',
      buttons: ['Restart Now', 'Later']
    }).then((result) => {
      if (result.response === 0) {
        autoUpdater.quitAndInstall();
      }
    });
  });

  autoUpdater.on('error', (err) => {
    console.error('Auto-updater error:', err);
  });

  // Check for updates on startup (production only)
  if (!CONFIG.isDev) {
    setTimeout(() => {
      autoUpdater.checkForUpdatesAndNotify();
    }, 5000);
  }
}

// ============== IPC HANDLERS ==============
function setupIPC() {
  // Get app info
  ipcMain.handle('get-app-info', () => ({
    version: app.getVersion(),
    name: app.getName(),
    isDev: CONFIG.isDev,
    paths: {
      userData: app.getPath('userData'),
      extensions: CONFIG.extensionsPath
    }
  }));

  // Backend API proxy
  ipcMain.handle('api-request', async (event, { method, endpoint, data }) => {
    const fetch = (await import('node-fetch')).default;
    const url = `http://localhost:${CONFIG.backendPort}${endpoint}`;
    
    try {
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: data ? JSON.stringify(data) : undefined
      });
      return await response.json();
    } catch (err) {
      console.error('API request failed:', err);
      throw err;
    }
  });

  // API key management
  ipcMain.handle('api-keys:load', async () => {
    return loadStoredApiKeys();
  });

  ipcMain.handle('api-keys:save', async (event, payload) => {
    const { provider, value, metadata } = payload || {};
    if (!provider) {
      throw new Error('Provider is required');
    }
    const entry = await upsertApiKey(provider, value || '', metadata || {});
    return entry;
  });

  ipcMain.handle('api-keys:delete', async (event, provider) => {
    if (!provider) {
      throw new Error('Provider is required');
    }
    await deleteApiKey(provider);
    return { success: true };
  });

  ipcMain.handle('api-keys:test', async (event, provider) => {
    if (!provider) {
      throw new Error('Provider is required');
    }
    const map = await loadStoredApiKeys();
    const entry = map[provider];
    if (!entry || !entry.value) {
      return {
        status: 'invalid',
        message: 'Save the configuration before testing',
        timestamp: new Date().toISOString(),
      };
    }

    const result = await validateProviderConfig(provider, entry);
    map[provider] = {
      ...entry,
      status: result.status,
      message: result.message,
      lastValidated: new Date().toISOString(),
    };
    await persistApiKeys(map);
    return {
      ...result,
      fingerprint: map[provider].fingerprint,
      timestamp: map[provider].lastValidated,
    };
  });

  // Open automation window for LinkedIn/job sites
  ipcMain.handle('open-automation', (event, url) => {
    return createAutomationWindow(url);
  });

  ipcMain.handle('extension:install-bundled', async () => {
    const bundledExtPath = CONFIG.isDev
      ? path.join(__dirname, '../extension')
      : path.join(process.resourcesPath, 'extension');

    if (!fs.existsSync(bundledExtPath)) {
      return { success: false, error: 'Extension bundle not found' };
    }

    try {
      const ext = await session.defaultSession.loadExtension(bundledExtPath, {
        allowFileAccess: true
      });
      return { success: true, extension: { id: ext.id, name: ext.name, path: bundledExtPath } };
    } catch (error) {
      return { success: false, error: error.message };
    }
  });

  ipcMain.handle('extension:open-folder', async () => {
    const folderPath = CONFIG.isDev
      ? path.join(__dirname, '../extension')
      : path.join(process.resourcesPath, 'extension');

    if (!fs.existsSync(folderPath)) {
      return { success: false, error: 'Extension folder not found' };
    }

    await shell.openPath(folderPath);
    return { success: true, path: folderPath };
  });

  // Install extension
  ipcMain.handle('install-extension', async (event, extPath) => {
    try {
      const ext = await session.defaultSession.loadExtension(extPath);
      return { success: true, extension: ext };
    } catch (err) {
      return { success: false, error: err.message };
    }
  });

  // Check for updates
  ipcMain.handle('check-updates', () => {
    autoUpdater.checkForUpdatesAndNotify();
  });

  // Restart app
  ipcMain.handle('restart-app', () => {
    app.relaunch();
    app.quit();
  });
}

// ============== APP LIFECYCLE ==============
app.whenReady().then(async () => {
  console.log('AI Smart Apply starting...');
  
  // Show splash screen
  createSplashWindow();

  // Setup IPC handlers
  setupIPC();

  // Start Python backend
  try {
    await startBackend();
    console.log('Backend started');
  } catch (err) {
    console.error('Backend failed to start:', err);
  }

  // Load extensions
  await loadExtensions();

  // Create main window
  createMainWindow();

  // Create system tray
  createTray();

  // Setup auto-updater
  setupAutoUpdater();

  // macOS: re-create window when dock icon clicked
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createMainWindow();
    } else if (mainWindow) {
      mainWindow.show();
    }
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('before-quit', () => {
  app.isQuitting = true;
  stopBackend();
});

app.on('quit', () => {
  stopBackend();
});

// Handle uncaught exceptions
process.on('uncaughtException', (err) => {
  console.error('Uncaught exception:', err);
});
