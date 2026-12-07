const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
  isDesktop: true,
  minimize: () => ipcRenderer.send('window:minimize'),
  close: () => ipcRenderer.send('window:close'),
  openControlCenter: () => ipcRenderer.send('window:openControlCenter'),
  toggleAlwaysOnTop: (enable) => ipcRenderer.send('window:toggleAlwaysOnTop', enable),
  savePosition: (x, y) => ipcRenderer.send('window:savePosition', { x, y }),
  setPosition: (x, y) => ipcRenderer.send('avatar:setPosition', { x, y }),
  getPosition: () => ipcRenderer.invoke('avatar:getPosition'),
  showAvatar: () => ipcRenderer.send('avatar:show'),
  hideAvatar: () => ipcRenderer.send('avatar:hide'),
  setClickThrough: (enable) => ipcRenderer.send('avatar:setClickThrough', enable),
  focusAvatar: () => ipcRenderer.send('avatar:focus'),
});
