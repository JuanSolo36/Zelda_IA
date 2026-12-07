# Zelda — Backend API & Brain

Módulo backend para el asistente virtual Zelda, desarrollado con FastAPI y SQLAlchemy.

## 📦 Estructura del Backend
- `app/api/`: Controladores de endpoints REST y WebSockets.
- `app/core/`: Configuración, constantes y seguridad.
- `app/database/`: Conexión de SQLAlchemy y base declarativa.
- `app/brain/`: Orquestador de LLM, parser de respuestas y gestor de contexto.
- `app/personality/`: Modelo de 8 rasgos y evolución paulatina.
- `app/emotions/`: Motor emocional reactivo.
- `app/memory/`: Niveles de memoria y búsqueda vectorial pgvector.
- `app/voice/`: Módulos abstractos STT y TTS.
- `app/avatar/`: Controlador de expresiones y estados del avatar.
- `app/models/`: Modelos ORM SQLAlchemy.
- `app/schemas/`: Esquemas de validación Pydantic.

## 🚀 Ejecución
```bash
# Crear y activar entorno virtual
python -m venv venv
.\venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -r requirements.txt

# Iniciar servidor
uvicorn app.main:app --reload --port 8000
```
