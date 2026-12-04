const { contextBridge, ipcRenderer } = require('electron');

// Expose safe window control API to renderer
contextBridge.exposeInMainWorld('electronAPI', {
  minimize: () => ipcRenderer.send('window-minimize'),
  maximize: () => ipcRenderer.send('window-maximize'),
  close: () => ipcRenderer.send('window-close'),
  onTrayAction: (callback) => ipcRenderer.on('tray-action', (_event, action) => callback(action)),
  platform: process.platform,
});
