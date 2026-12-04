const { app, BrowserWindow, ipcMain, Tray, Menu, nativeImage, shell } = require('electron');
const path = require('path');
const isDev = process.env.NODE_ENV === 'development' || !app.isPackaged;

let mainWindow = null;
let tray = null;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 900,
    minHeight: 600,
    frame: false,           // Custom titlebar
    transparent: false,
    backgroundColor: '#0a0a0f',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      webSecurity: false,    // Allow loading local resources in dev
    },
    icon: path.join(__dirname, '../renderer/public/icon.png'),
    show: false,
  });

  // Load app
  if (isDev) {
    mainWindow.loadURL('http://localhost:5173');
    // mainWindow.webContents.openDevTools();
  } else {
    mainWindow.loadFile(path.join(__dirname, '../dist/index.html'));
  }

  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });

  // Prevent navigation away from the app
  mainWindow.webContents.on('will-navigate', (e, url) => {
    if (!url.startsWith('http://localhost:5173') && !url.startsWith('file://')) {
      e.preventDefault();
      shell.openExternal(url);
    }
  });
}

// ---------------------------------------------------------------------------
// Tray icon (spec section 84)
// ---------------------------------------------------------------------------
function createTray() {
  // Use a simple 16x16 image or the app icon
  const iconPath = path.join(__dirname, '../renderer/public/tray.png');
  try {
    tray = new Tray(iconPath);
  } catch {
    tray = new Tray(nativeImage.createEmpty());
  }

  const contextMenu = Menu.buildFromTemplate([
    { label: 'Open Nova', click: () => { if (mainWindow) mainWindow.show(); else createWindow(); } },
    { type: 'separator' },
    { label: 'Pause Listening', click: () => mainWindow?.webContents.send('tray-action', 'pause') },
    { label: 'Resume Listening', click: () => mainWindow?.webContents.send('tray-action', 'resume') },
    { label: 'Stop Current Task', click: () => mainWindow?.webContents.send('tray-action', 'stop') },
    { type: 'separator' },
    { label: 'Settings', click: () => mainWindow?.webContents.send('tray-action', 'settings') },
    { type: 'separator' },
    { label: 'Exit', click: () => app.quit() },
  ]);

  tray.setToolTip('Nova — AI Computer Agent');
  tray.setContextMenu(contextMenu);
  tray.on('double-click', () => {
    if (mainWindow) mainWindow.show();
    else createWindow();
  });
}

// ---------------------------------------------------------------------------
// Window control IPC (custom titlebar)
// ---------------------------------------------------------------------------
ipcMain.on('window-minimize', () => mainWindow?.minimize());
ipcMain.on('window-maximize', () => {
  if (mainWindow?.isMaximized()) mainWindow.unmaximize();
  else mainWindow?.maximize();
});
ipcMain.on('window-close', () => {
  mainWindow?.hide(); // Hide to tray instead of closing
});

// ---------------------------------------------------------------------------
// App lifecycle
// ---------------------------------------------------------------------------
app.whenReady().then(() => {
  createWindow();
  createTray();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    // Keep running in tray on Windows
  }
});

app.on('before-quit', () => {
  if (tray) tray.destroy();
});
