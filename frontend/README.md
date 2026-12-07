# Zelda — Frontend Desktop & Web UI

Interfaz de usuario moderna y reactiva para el asistente virtual Zelda, desarrollada con React, TypeScript, Vite y Tailwind CSS.

## 📦 Estructura del Frontend
- `src/components/layout/`: Barra superior de estado (Header) y barra inferior (StatusBar).
- `src/components/avatar/`: Componente `AvatarPlaceholder` interactivo con expresiones, emociones, parpadeo y animación de habla.
- `src/components/chat/`: Contenedor de chat, lista de mensajes y barra de entrada con Push-To-Talk.
- `src/components/personality/`: Panel lateral con sliders para los 8 rasgos de personalidad y evolución automática.
- `src/stores/`: Gestión de estado global con Zustand (`useZeldaStore`, `useChatStore`).
- `src/services/`: Cliente API HTTP y WebSockets.
- `src/types/`: Definiciones e interfaces TypeScript para personalidad, emociones, chat y avatar.

## 🚀 Ejecución
```bash
# Instalar dependencias
npm install

# Iniciar servidor de desarrollo
npm run dev

# Compilar para producción
npm run build
```
