import os
import time
import shutil
import subprocess
import logging
from typing import List, Optional

from app.git.types import GitCheckpoint

logger = logging.getLogger(__name__)


class GitCheckpointManager:
    """Gestor de checkpoints locales y seguros con Git."""

    @staticmethod
    def _find_git() -> Optional[str]:
        return shutil.which("git") or shutil.which("git.exe") or r"C:\Program Files\Git\cmd\git.exe"

    @classmethod
    def create_checkpoint(cls, repo_dir: str, message: str) -> Optional[GitCheckpoint]:
        """Crea un checkpoint local (tag ligero) para permitir rollback seguro."""
        real_dir = os.path.realpath(repo_dir)
        git_exe = cls._find_git()

        if not git_exe or not os.path.isdir(os.path.join(real_dir, ".git")):
            logger.warning(f"No es un repositorio Git válido: {real_dir}")
            return None

        tag_name = f"zelda-checkpoint-{int(time.time())}"
        checkpoint_id = f"chk-{int(time.time())}"

        try:
            # Obtener commit actual
            res_c = subprocess.run(
                [git_exe, "rev-parse", "HEAD"],
                cwd=real_dir,
                capture_output=True,
                text=True,
                shell=False,
                timeout=5
            )
            commit_hash = res_c.stdout.strip() if res_c.returncode == 0 else "unknown"

            # Crear tag local
            res_t = subprocess.run(
                [git_exe, "tag", "-a", tag_name, "-m", f"Zelda Checkpoint: {message}"],
                cwd=real_dir,
                capture_output=True,
                text=True,
                shell=False,
                timeout=5
            )
            if res_t.returncode != 0:
                # Si falló tag anotado, intentar tag ligero
                subprocess.run(
                    [git_exe, "tag", tag_name],
                    cwd=real_dir,
                    capture_output=True,
                    shell=False,
                    timeout=5
                )

            logger.info(f"Checkpoint '{tag_name}' creado exitosamente en {real_dir}")
            return GitCheckpoint(
                checkpoint_id=checkpoint_id,
                tag_name=tag_name,
                message=message,
                commit_hash=commit_hash,
                source="untrusted_project_data"
            )
        except Exception as e:
            logger.error(f"Error al crear checkpoint Git: {e}")
            return None

    @classmethod
    def restore_checkpoint(cls, repo_dir: str, tag_name: str) -> bool:
        """Restaura el estado del repositorio al checkpoint especificado."""
        real_dir = os.path.realpath(repo_dir)
        git_exe = cls._find_git()

        if not git_exe or not os.path.isdir(os.path.join(real_dir, ".git")):
            return False

        try:
            # Restaurar archivos al tag indicado
            res = subprocess.run(
                [git_exe, "checkout", tag_name, "--", "."],
                cwd=real_dir,
                capture_output=True,
                text=True,
                shell=False,
                timeout=10
            )
            return res.returncode == 0
        except Exception as e:
            logger.error(f"Error al restaurar checkpoint '{tag_name}': {e}")
            return False

    @classmethod
    def list_checkpoints(cls, repo_dir: str) -> List[GitCheckpoint]:
        """Lista los checkpoints de Zelda disponibles en el repositorio."""
        real_dir = os.path.realpath(repo_dir)
        git_exe = cls._find_git()
        if not git_exe or not os.path.isdir(os.path.join(real_dir, ".git")):
            return []

        checkpoints: List[GitCheckpoint] = []
        try:
            res = subprocess.run(
                [git_exe, "tag", "-l", "zelda-checkpoint-*"],
                cwd=real_dir,
                capture_output=True,
                text=True,
                shell=False,
                timeout=5
            )
            if res.returncode == 0:
                for line in res.stdout.splitlines():
                    t = line.strip()
                    if t:
                        checkpoints.append(GitCheckpoint(
                            checkpoint_id=t.replace("zelda-checkpoint-", "chk-"),
                            tag_name=t,
                            message="Punto de restauración Zelda",
                            source="untrusted_project_data"
                        ))
        except Exception as e:
            logger.debug(f"Error listando tags: {e}")

        return checkpoints
