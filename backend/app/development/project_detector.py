import os
import json
import glob
import logging
from typing import Dict, List, Any, Optional

from app.development.types import ProjectInfo, ProjectKind
from app.tools.security import PathSecurityValidator

logger = logging.getLogger(__name__)


class ProjectDetector:
    """Detector estático y seguro de proyectos, frameworks, lenguajes y herramientas."""

    @classmethod
    def analyze_directory(cls, root_path: str) -> Optional[ProjectInfo]:
        """Inspecciona estáticamente el directorio para identificar el stack tecnológico sin ejecutar código."""
        real_path = os.path.realpath(root_path)
        if not os.path.isdir(real_path):
            return None

        project_name = os.path.basename(real_path)
        frameworks: List[str] = []
        languages: List[str] = []
        directories: Dict[str, str] = {}
        test_frameworks: List[str] = []
        available_scripts: List[str] = []
        config_files: List[str] = []

        # 1. Detectar subdirectorios principales
        common_subdirs = ["frontend", "backend", "src", "app", "tests", "public", "dist", "components"]
        for d in common_subdirs:
            p = os.path.join(real_path, d)
            if os.path.isdir(p):
                directories[d] = p

        # 2. Detectar repositorio Git
        has_git = os.path.isdir(os.path.join(real_path, ".git"))

        # 3. Detectar Node.js / Frontend (en raíz o en frontend/)
        pkg_paths = [
            os.path.join(real_path, "package.json"),
            os.path.join(real_path, "frontend", "package.json")
        ]
        for pkg_p in pkg_paths:
            if os.path.isfile(pkg_p):
                config_files.append(os.path.relpath(pkg_p, real_path))
                if "JavaScript" not in languages:
                    languages.append("JavaScript")
                try:
                    with open(pkg_p, "r", encoding="utf-8", errors="ignore") as f:
                        data = json.load(f)

                    # Scripts disponibles
                    scripts = data.get("scripts", {})
                    for s in scripts.keys():
                        if s not in available_scripts:
                            available_scripts.append(s)

                    # Dependencias
                    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
                    if "react" in deps and "React" not in frameworks:
                        frameworks.append("React")
                    if "vite" in deps and "Vite" not in frameworks:
                        frameworks.append("Vite")
                    if "vue" in deps and "Vue" not in frameworks:
                        frameworks.append("Vue")
                    if "@angular/core" in deps and "Angular" not in frameworks:
                        frameworks.append("Angular")
                    if "next" in deps and "Next.js" not in frameworks:
                        frameworks.append("Next.js")
                    if "typescript" in deps or os.path.isfile(os.path.join(os.path.dirname(pkg_p), "tsconfig.json")):
                        if "TypeScript" not in languages:
                            languages.append("TypeScript")
                    if "vitest" in deps and "vitest" not in test_frameworks:
                        test_frameworks.append("vitest")
                    if "jest" in deps and "jest" not in test_frameworks:
                        test_frameworks.append("jest")
                except Exception as e:
                    logger.debug(f"Error al analizar {pkg_p}: {e}")

        # 4. Detectar Python / Backend (en raíz o en backend/)
        py_configs = [
            ("requirements.txt", real_path),
            ("pyproject.toml", real_path),
            ("setup.cfg", real_path),
            ("requirements.txt", os.path.join(real_path, "backend")),
            ("pyproject.toml", os.path.join(real_path, "backend")),
        ]
        for cfg_name, cfg_dir in py_configs:
            cfg_p = os.path.join(cfg_dir, cfg_name)
            if os.path.isfile(cfg_p):
                rel = os.path.relpath(cfg_p, real_path)
                if rel not in config_files:
                    config_files.append(rel)
                if "Python" not in languages:
                    languages.append("Python")

                # Analizar dependencias de Python
                try:
                    with open(cfg_p, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read().lower()
                    if "fastapi" in content and "FastAPI" not in frameworks:
                        frameworks.append("FastAPI")
                    if "django" in content and "Django" not in frameworks:
                        frameworks.append("Django")
                    if "flask" in content and "Flask" not in frameworks:
                        frameworks.append("Flask")
                    if "pytest" in content and "pytest" not in test_frameworks:
                        test_frameworks.append("pytest")
                except Exception as e:
                    logger.debug(f"Error al analizar {cfg_p}: {e}")

        # 5. Conteo de archivos de prueba
        test_files = glob.glob(os.path.join(real_path, "**/test_*.py"), recursive=True) + \
                     glob.glob(os.path.join(real_path, "**/*_test.py"), recursive=True) + \
                     glob.glob(os.path.join(real_path, "**/*.test.ts*"), recursive=True) + \
                     glob.glob(os.path.join(real_path, "**/*.spec.ts*"), recursive=True)

        total_test_files = len(test_files)
        if total_test_files > 0 and "pytest" not in test_frameworks and "Python" in languages:
            test_frameworks.append("pytest")

        # 6. Determinar tipo de proyecto
        has_python = "Python" in languages
        has_node = "JavaScript" in languages or "TypeScript" in languages

        if has_python and has_node:
            kind = ProjectKind.FULLSTACK
        elif has_node:
            kind = ProjectKind.FRONTEND
        elif has_python:
            kind = ProjectKind.BACKEND
        else:
            kind = ProjectKind.UNKNOWN

        return ProjectInfo(
            project_path=real_path,
            project_name=project_name,
            project_type=kind,
            frameworks=frameworks,
            languages=languages,
            directories=directories,
            test_frameworks=test_frameworks,
            available_scripts=available_scripts,
            total_test_files=total_test_files,
            has_git=has_git,
            config_files=config_files
        )
