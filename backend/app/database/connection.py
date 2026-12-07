import logging
from typing import Generator, Dict, Any
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from app.core.config import settings
from app.database.base import Base

logger = logging.getLogger(__name__)

def _create_db_engine():
    """Crea el engine de base de datos probando PostgreSQL y usando SQLite como fallback si está offline."""
    if "postgresql" in settings.DATABASE_URL:
        try:
            pg_engine = create_engine(
                settings.DATABASE_URL,
                echo=settings.DB_ECHO,
                pool_pre_ping=True,
                connect_args={"connect_timeout": 2}
            )
            # Probar conexión real inmediata
            with pg_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Conectado exitosamente a PostgreSQL.")
            return pg_engine, False
        except Exception as e:
            logger.warning(f"PostgreSQL no disponible en {settings.DATABASE_URL} ({e}). Utilizando base de datos SQLite local.")
    
    # Fallback local SQLite
    sqlite_url = "sqlite:///./zelda_local.db"
    sqlite_engine = create_engine(
        sqlite_url,
        connect_args={"check_same_thread": False},
        echo=settings.DB_ECHO
    )
    logger.info(f"Engine de base de datos inicializado con SQLite local: {sqlite_url}")
    return sqlite_engine, True


engine, is_sqlite = _create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Crea todas las tablas definidas en SQLAlchemy y migra columnas nuevas."""
    if engine is not None:
        try:
            from app.models.personality import PersonalityProfileModel, PersonalityChangeModel
            from app.models.memory import MemoryModel
            from app.models.agent import AgentTaskModel, AgentTaskStepModel
            Base.metadata.create_all(bind=engine)

            # Migración automática de columnas para SQLite si la tabla memories ya existía previamente
            with engine.connect() as conn:
                res = conn.execute(text("PRAGMA table_info(memories)")).fetchall()
                existing_cols = {row[1] for row in res}
                
                columns_to_add = [
                    ("summary", "TEXT"),
                    ("memory_type", "VARCHAR(32) DEFAULT 'fact'"),
                    ("importance_level", "VARCHAR(16) DEFAULT 'medium'"),
                    ("status", "VARCHAR(32) DEFAULT 'active'"),
                    ("related_project", "VARCHAR(64)"),
                    ("tags_json", "TEXT"),
                    ("metadata_json", "TEXT"),
                    ("last_accessed_at", "DATETIME"),
                    ("expires_at", "DATETIME"),
                    ("access_count", "INTEGER DEFAULT 0")
                ]
                
                for col_name, col_type in columns_to_add:
                    if col_name not in existing_cols:
                        try:
                            conn.execute(text(f"ALTER TABLE memories ADD COLUMN {col_name} {col_type}"))
                            conn.commit()
                            logger.info(f"Columna '{col_name}' añadida a tabla 'memories'.")
                        except Exception as alter_err:
                            logger.debug(f"Columna {col_name} ya existe o fallo al alterar: {alter_err}")

            logger.info("Tablas de base de datos verificadas/creadas correctamente.")
        except Exception as e:
            logger.error(f"Error al crear tablas en base de datos: {e}")


# Inicializar tablas automáticamente
init_db()


from contextlib import contextmanager


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Context manager para obtener una sesión segura de base de datos."""
    if SessionLocal is None:
        raise RuntimeError("Base de datos no inicializada")
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_db() -> Generator[Session, None, None]:
    """Generador de sesiones de base de datos para inyección de dependencias en FastAPI."""
    if SessionLocal is None:
        raise RuntimeError("Base de datos no inicializada")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> Dict[str, Any]:
    """Comprueba la conexión con la base de datos de forma segura."""
    if engine is None:
        return {
            "connected": False,
            "details": "Engine no inicializado"
        }
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "connected": True,
            "details": "PostgreSQL conectado correctamente"
        }
    except Exception as e:
        logger.debug(f"Verificación de base de datos fallida: {e}")
        return {
            "connected": False,
            "details": f"No se pudo conectar a la base de datos: {str(e)}"
        }
