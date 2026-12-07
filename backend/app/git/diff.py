import os
import shutil
import subprocess
import logging
from typing import Optional

from app.git.types import GitDiff

logger = logging.getLogger(__name__)


class GitDiffInspector:
    """Inspección declarativa de diffs en repositorios Git locales."""

    @staticmethod
    def _find_git() -> Optional[str]:
        return shutil.which("git") or shutil.which("git.exe") or r"C:\Program Files\Git\cmd\git.exe"

    @classmethod
    def get_diff(cls, repo_dir: str, target_file: Optional[str] = None) -> GitDiff:
        real_dir = os.path.realpath(repo_dir)
        git_exe = cls._find_git()

        if not git_exe or not os.path.isdir(os.path.join(real_dir, ".git")):
            return GitDiff(diff_content="", files_changed=[], insertions=0, deletions=0)

        cmd = [git_exe, "diff"]
        if target_file:
            cmd.extend(["--", target_file])

        try:
            res = subprocess.run(
                cmd,
                cwd=real_dir,
                capture_output=True,
                text=True,
                shell=False,
                timeout=5
            )
            diff_text = res.stdout if res.returncode == 0 else ""
        except Exception as e:
            logger.debug(f"Error al obtener diff: {e}")
            diff_text = ""

        # Contar archivos, inserciones y eliminaciones
        files: list = []
        insertions = 0
        deletions = 0

        for line in diff_text.splitlines():
            if line.startswith("+++ b/"):
                f = line[6:].strip()
                if f not in files:
                    files.append(f)
            elif line.startswith("+") and not line.startswith("+++"):
                insertions += 1
            elif line.startswith("-") and not line.startswith("---"):
                deletions += 1

        return GitDiff(
            diff_content=diff_text,
            files_changed=files,
            insertions=insertions,
            deletions=deletions,
            source="untrusted_project_data"
        )
