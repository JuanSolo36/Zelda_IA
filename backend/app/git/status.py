import os
import shutil
import subprocess
import logging
from typing import Optional

from app.git.types import GitStatus

logger = logging.getLogger(__name__)


class GitStatusInspector:
    """Inspección declarativa y segura del estado de un repositorio Git."""

    @staticmethod
    def _find_git() -> Optional[str]:
        return shutil.which("git") or shutil.which("git.exe") or r"C:\Program Files\Git\cmd\git.exe"

    @classmethod
    def get_status(cls, repo_dir: str) -> GitStatus:
        real_dir = os.path.realpath(repo_dir)
        git_exe = cls._find_git()

        if not git_exe or not os.path.isdir(os.path.join(real_dir, ".git")):
            return GitStatus(is_clean=True, current_branch="unknown", total_changed_files=0)

        branch = "main"
        try:
            res_b = subprocess.run(
                [git_exe, "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=real_dir,
                capture_output=True,
                text=True,
                shell=False,
                timeout=5
            )
            if res_b.returncode == 0 and res_b.stdout.strip():
                branch = res_b.stdout.strip()
        except Exception as e:
            logger.debug(f"Error al obtener rama actual: {e}")

        modified: list = []
        staged: list = []
        untracked: list = []

        try:
            res_s = subprocess.run(
                [git_exe, "status", "--porcelain"],
                cwd=real_dir,
                capture_output=True,
                text=True,
                shell=False,
                timeout=5
            )
            if res_s.returncode == 0:
                for line in res_s.stdout.splitlines():
                    if len(line) < 3:
                        continue
                    code = line[:2]
                    file_path = line[3:].strip()
                    if code.startswith("?") or code.endswith("?"):
                        untracked.append(file_path)
                    elif code[0] in ("M", "A", "D", "R", "C"):
                        staged.append(file_path)
                    elif code[1] in ("M", "D"):
                        modified.append(file_path)
        except Exception as e:
            logger.debug(f"Error al obtener status porcelain: {e}")

        total = len(modified) + len(staged) + len(untracked)
        return GitStatus(
            current_branch=branch,
            is_clean=(total == 0),
            modified_files=modified,
            staged_files=staged,
            untracked_files=untracked,
            total_changed_files=total,
            source="untrusted_project_data"
        )
