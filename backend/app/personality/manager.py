import uuid
import logging
import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.database.connection import SessionLocal
from app.models.personality import PersonalityProfileModel, PersonalityChangeModel
from app.schemas.personality import PersonalityTraits, PersonalityProfile, PersonalityChangeLog
from app.personality.traits import ORIGINAL_PERSONALITY_TRAITS, clamp_trait_value
from app.personality.evolution import EvolutionEngine

logger = logging.getLogger(__name__)


class PersonalityManager:
    """Administrador central persistente de la personalidad de Zelda y su auditoría."""

    def __init__(self):
        self.evolution_engine = EvolutionEngine(step_size=0.005)
        self._ensure_initial_profile()

    def _ensure_initial_profile(self) -> None:
        """Verifica o crea el perfil inicial en la base de datos."""
        if SessionLocal is None:
            return
        db = SessionLocal()
        try:
            profile = db.query(PersonalityProfileModel).filter(PersonalityProfileModel.id == "default").first()
            if not profile:
                profile = PersonalityProfileModel(
                    id="default",
                    name="Zelda",
                    friendly=ORIGINAL_PERSONALITY_TRAITS.friendly,
                    curiosity=ORIGINAL_PERSONALITY_TRAITS.curiosity,
                    empathy=ORIGINAL_PERSONALITY_TRAITS.empathy,
                    humor=ORIGINAL_PERSONALITY_TRAITS.humor,
                    confidence=ORIGINAL_PERSONALITY_TRAITS.confidence,
                    energy=ORIGINAL_PERSONALITY_TRAITS.energy,
                    formality=ORIGINAL_PERSONALITY_TRAITS.formality,
                    sarcasm=ORIGINAL_PERSONALITY_TRAITS.sarcasm,
                    auto_evolution=True,
                    version=1,
                    is_active=True
                )
                db.add(profile)
                db.commit()
                logger.info("Perfil inicial de personalidad de Zelda creado en base de datos.")
        except Exception as e:
            logger.warning(f"No se pudo verificar perfil inicial en DB (usando memoria): {e}")
        finally:
            db.close()

    def get_profile(self) -> PersonalityProfile:
        """Obtiene el perfil completo actual con rasgos y configuración."""
        if SessionLocal is not None:
            db = SessionLocal()
            try:
                profile = db.query(PersonalityProfileModel).filter(PersonalityProfileModel.id == "default").first()
                if profile:
                    traits = PersonalityTraits(
                        friendly=profile.friendly,
                        curiosity=profile.curiosity,
                        empathy=profile.empathy,
                        humor=profile.humor,
                        confidence=profile.confidence,
                        energy=profile.energy,
                        formality=profile.formality,
                        sarcasm=profile.sarcasm
                    )
                    return PersonalityProfile(
                        id=profile.id,
                        name=profile.name,
                        auto_evolution=profile.auto_evolution,
                        version=profile.version,
                        traits=traits,
                        original_traits=ORIGINAL_PERSONALITY_TRAITS,
                        created_at=profile.created_at,
                        updated_at=profile.updated_at
                    )
            except Exception as e:
                logger.debug(f"Error al leer perfil de DB: {e}")
            finally:
                db.close()

        # Fallback en memoria
        return PersonalityProfile(
            id="default",
            name="Zelda",
            auto_evolution=True,
            version=1,
            traits=ORIGINAL_PERSONALITY_TRAITS,
            original_traits=ORIGINAL_PERSONALITY_TRAITS
        )

    def get_current_traits(self) -> PersonalityTraits:
        """Retorna únicamente los rasgos actuales."""
        return self.get_profile().traits

    def update_traits(
        self,
        new_traits: PersonalityTraits,
        reason: str = "Ajuste manual del usuario",
        automatic: bool = False,
        confidence: float = 1.0,
        evidence: Optional[str] = None
    ) -> PersonalityTraits:
        """Actualiza uno o varios rasgos y registra los cambios en la tabla de auditoría."""
        current_profile = self.get_profile()
        old_traits = current_profile.traits

        changes_to_log = []
        trait_names = ["friendly", "curiosity", "empathy", "humor", "confidence", "energy", "formality", "sarcasm"]

        for t in trait_names:
            old_v = getattr(old_traits, t)
            new_v = clamp_trait_value(getattr(new_traits, t))
            if abs(old_v - new_v) > 0.0001:
                changes_to_log.append((t, old_v, new_v))

        if not changes_to_log:
            return old_traits

        if SessionLocal is not None:
            db = SessionLocal()
            try:
                profile = db.query(PersonalityProfileModel).filter(PersonalityProfileModel.id == "default").first()
                if not profile:
                    profile = PersonalityProfileModel(id="default", name="Zelda")
                    db.add(profile)

                for t, old_v, new_v in changes_to_log:
                    setattr(profile, t, new_v)
                    # Registrar en auditoría
                    change_record = PersonalityChangeModel(
                        profile_id=profile.id,
                        trait=t,
                        old_value=old_v,
                        new_value=new_v,
                        reason=reason,
                        evidence=evidence,
                        confidence=confidence,
                        automatic=automatic
                    )
                    db.add(change_record)

                profile.version += 1
                profile.updated_at = datetime.datetime.now(datetime.timezone.utc)
                db.commit()
                logger.info(f"Registrados {len(changes_to_log)} cambios de personalidad (auto={automatic})")
            except Exception as e:
                db.rollback()
                logger.error(f"Error al actualizar personalidad en DB: {e}")
            finally:
                db.close()

        return new_traits

    def restore_original_traits(self) -> PersonalityTraits:
        """Restaura todos los rasgos a los valores originales de fábrica."""
        logger.info("Restaurando personalidad de Zelda a los valores originales de fábrica.")
        return self.update_traits(
            new_traits=ORIGINAL_PERSONALITY_TRAITS,
            reason="Restauración a valores originales de fábrica",
            automatic=False,
            confidence=1.0
        )

    def set_auto_evolution(self, enabled: bool) -> bool:
        """Activa o desactiva la evolución paulatina automática."""
        if SessionLocal is not None:
            db = SessionLocal()
            try:
                profile = db.query(PersonalityProfileModel).filter(PersonalityProfileModel.id == "default").first()
                if profile:
                    profile.auto_evolution = enabled
                    db.commit()
                    logger.info(f"Evolución automática configurada a: {enabled}")
                    return enabled
            except Exception as e:
                db.rollback()
                logger.error(f"Error al cambiar auto_evolution en DB: {e}")
            finally:
                db.close()
        return enabled

    def get_audit_history(self, limit: int = 50) -> List[PersonalityChangeLog]:
        """Obtiene el historial cronológico de cambios de personalidad."""
        if SessionLocal is not None:
            db = SessionLocal()
            try:
                records = (
                    db.query(PersonalityChangeModel)
                    .order_by(PersonalityChangeModel.created_at.desc())
                    .limit(limit)
                    .all()
                )
                return [
                    PersonalityChangeLog(
                        id=r.id,
                        trait=r.trait,
                        old_value=r.old_value,
                        new_value=r.new_value,
                        reason=r.reason,
                        evidence=r.evidence,
                        confidence=r.confidence,
                        automatic=r.automatic,
                        created_at=r.created_at
                    )
                    for r in records
                ]
            except Exception as e:
                logger.debug(f"Error al consultar auditoría de DB: {e}")
            finally:
                db.close()
        return []


personality_manager = PersonalityManager()
