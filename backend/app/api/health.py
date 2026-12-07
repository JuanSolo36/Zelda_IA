import datetime
from fastapi import APIRouter
from app.core.config import settings
from app.database.connection import check_database_connection

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", summary="Verificar estado de salud del sistema")
async def health_check():
    """
    Retorna el estado de operatividad del backend de Zelda y la conectividad a PostgreSQL.
    """
    db_status = check_database_connection()
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "database": db_status,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }
