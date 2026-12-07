const { app, BrowserWindow, screen, ipcMain, Tray, Menu, nativeImage } = require('electron');
const path = require('path');
const fs = require('fs');

// Singleton lock para asegurar una sola instancia del avatar
const gotTheLock = app.requestSingleInstanceLock();
if (!gotTheLock) {
  app.quit();
}

let overlayWindow = null;
let controlCenterWindow = null;
let tray = null;

const CONFIG_PATH = path.join(app.getPath('userData'), 'zelda_desktop_config.json');

function loadConfig() {
  try {
    if (fs.existsSync(CONFIG_PATH)) {
      return JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf-8'));
    }
  } catch (e) {
    console.error('Error cargando configuración:', e);
  }
  return { x: null, y: null, alwaysOnTop: true, openAtLogin: false };
}

function saveConfig(data) {
  try {
    const current = loadConfig();
    const merged = { ...current, ...data };
    fs.writeFileSync(CONFIG_PATH, JSON.stringify(merged, null, 2), 'utf-8');
  } catch (e) {
    console.error('Error guardando configuración:', e);
  }
}

function validateWindowBounds(savedX, savedY, width, height) {
  const displays = screen.getAllDisplays();
  const primary = screen.getPrimaryDisplay();
  const primaryWorkArea = primary.workArea;

  // Si no hay posición guardada, colocar abajo a la izquierda del monitor principal (HOME)
  if (savedX === null || savedY === null || isNaN(savedX) || isNaN(savedY)) {
    return {
      x: primaryWorkArea.x + 20,
      y: primaryWorkArea.y + primaryWorkArea.height - height - 20,
    };
  }

  // Verificar si la posición guardada intersecta con alguna pantalla visible
  for (const display of displays) {
    const wa = display.workArea;
    const isVisibleX = savedX + width > wa.x && savedX < wa.x + wa.width;
    const isVisibleY = savedY + height > wa.y && savedY < wa.y + wa.height;

    if (isVisibleX && isVisibleY) {
      // Ajustar si se desborda de la pantalla
      const clampedX = Math.max(wa.x, Math.min(wa.x + wa.width - width, savedX));
      const clampedY = Math.max(wa.y, Math.min(wa.y + wa.height - height, savedY));
      return { x: clampedX, y: clampedY };
    }
  }

  // Fallback seguro: HOME (abajo a la izquierda del monitor principal)
  return {
    x: primaryWorkArea.x + 20,
    y: primaryWorkArea.y + primaryWorkArea.height - height - 20,
  };
}

function createOverlayWindow() {
  if (overlayWindow) return;

  const width = 340;
  const height = 440;
  const config = loadConfig();
  const { x, y } = validateWindowBounds(config.x, config.y, width, height);

  overlayWindow = new BrowserWindow({
    width,
    height,
    x,
    y,
    frame: false,
    transparent: true,
    alwaysOnTop: config.alwaysOnTop !== false,
    skipTaskbar: false,
    resizable: false,
    hasShadow: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      nodeIntegration: false,
      contextIsolation: true,
    },
  });

  const devUrl = 'http://localhost:5173/?mode=overlay';
  const prodUrl = `file://${path.join(__dirname, '../dist/index.html')}?mode=overlay`;

  const targetUrl = process.env.NODE_ENV === 'production' && fs.existsSync(path.join(__dirname, '../dist/index.html'))
    ? prodUrl
    : devUrl;

  overlayWindow.loadURL(targetUrl);

  // Guardar posición al mover la ventana
  overlayWindow.on('moved', () => {
    if (!overlayWindow) return;
    const [curX, curY] = overlayWindow.getPosition();
    saveConfig({ x: curX, y: curY });
  });

  overlayWindow.on('closed', () => {
    overlayWindow = null;
  });
}

function createControlCenterWindow() {
  if (controlCenterWindow) {
    controlCenterWindow.show();
    controlCenterWindow.focus();
    return;
  }

  controlCenterWindow = new BrowserWindow({
    width: 1280,
    height: 850,
    minWidth: 900,
    minHeight: 600,
    title: 'Zelda Control Center',
    backgroundColor: '#0b0f19',
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      nodeIntegration: false,
      contextIsolation: true,
    },
  });

  const devUrl = 'http://localhost:5173/?mode=control-center';
  const prodUrl = `file://${path.join(__dirname, '../dist/index.html')}?mode=control-center`;

  const targetUrl = process.env.NODE_ENV === 'production' && fs.existsSync(path.join(__dirname, '../dist/index.html'))
    ? prodUrl
    : devUrl;

  controlCenterWindow.loadURL(targetUrl);

  // Cerrar el chat NO cierra el avatar ni Electron
  controlCenterWindow.on('closed', () => {
    controlCenterWindow = null;
  });
}

function createTray() {
  if (tray) return;

  const iconSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 100 100"><circle cx="50" cy="50" r="45" fill="#10b981"/><text x="50" y="65" font-size="45" text-anchor="middle" fill="#ffffff" font-family="sans-serif">Z</text></svg>`;
  const icon = nativeImage.createFromBuffer(Buffer.from(iconSvg));

  tray = new Tray(icon.resize({ width: 16, height: 16 }));
  tray.setToolTip('Zelda — Asistente de Escritorio');

  const contextMenu = Menu.buildFromTemplate([
    {
      label: '🧝 Zelda Desktop',
      enabled: false,
    },
    { type: 'separator' },
    {
      label: '💬 Abrir Chat / Control Center',
      click: () => createControlCenterWindow(),
    },
    {
      label: '👁️ Mostrar / Ocultar Avatar',
      click: () => {
        if (overlayWindow) {
          if (overlayWindow.isVisible()) {
            overlayWindow.hide();
          } else {
            overlayWindow.show();
          }
        }
      },
    },
    {
      label: '📍 Restablecer posición (HOME)',
      click: () => {
        if (overlayWindow) {
          const { x, y } = validateWindowBounds(null, null, 340, 440);
          overlayWindow.setPosition(x, y);
          saveConfig({ x, y });
        }
      },
    },
    {
      label: '🚀 Iniciar con Windows',
      type: 'checkbox',
      checked: app.getLoginItemSettings().openAtLogin,
      click: (menuItem) => {
        app.setLoginItemSettings({
          openAtLogin: menuItem.checked,
          openAsHidden: true,
        });
        saveConfig({ openAtLogin: menuItem.checked });
      },
    },
    { type: 'separator' },
    {
      label: '❌ Salir de Zelda',
      click: () => {
        app.isQuitting = true;
        app.quit();
      },
    },
  ]);

  tray.setContextMenu(contextMenu);
  tray.on('double-click', () => {
    if (overlayWindow) {
      overlayWindow.show();
      overlayWindow.focus();
    }
  });
}

// IPC Handlers
ipcMain.on('window:minimize', () => {
  if (overlayWindow) overlayWindow.hide();
});

ipcMain.on('window:close', () => {
  if (overlayWindow) overlayWindow.hide();
});

ipcMain.on('window:openControlCenter', () => {
  createControlCenterWindow();
});

ipcMain.on('window:toggleAlwaysOnTop', (event, enable) => {
  if (overlayWindow) {
    overlayWindow.setAlwaysOnTop(enable);
    saveConfig({ alwaysOnTop: enable });
  }
});

ipcMain.on('window:savePosition', (event, { x, y }) => {
  saveConfig({ x, y });
});

// APIs para DesktopAvatarController
ipcMain.on('avatar:show', () => {
  if (overlayWindow) overlayWindow.show();
});

ipcMain.on('avatar:hide', () => {
  if (overlayWindow) overlayWindow.hide();
});

ipcMain.on('avatar:setPosition', (event, { x, y }) => {
  if (overlayWindow) {
    overlayWindow.setPosition(x, y);
    saveConfig({ x, y });
  }
});

ipcMain.handle('avatar:getPosition', () => {
  if (overlayWindow) {
    const [x, y] = overlayWindow.getPosition();
    return { x, y };
  }
  return loadConfig();
});

ipcMain.on('avatar:setClickThrough', (event, enable) => {
  if (overlayWindow) {
    overlayWindow.setIgnoreMouseEvents(enable, { forward: true });
  }
});

ipcMain.on('avatar:focus', () => {
  if (overlayWindow) {
    overlayWindow.focus();
  }
});

app.on('second-instance', () => {
  if (overlayWindow) {
    if (!overlayWindow.isVisible()) overlayWindow.show();
    overlayWindow.focus();
  }
});

app.whenReady().then(() => {
  createOverlayWindow();
  createTray();

  app.on('activate', () => {
    if (!overlayWindow) {
      createOverlayWindow();
    }
  });
});

app.on('window-all-closed', () => {
  // Mantener corriendo en la bandeja mientras la app no sea cerrada explícitamente desde el Tray
  if (process.platform !== 'darwin' && !tray && app.isQuitting) {
    app.quit();
  }
});
