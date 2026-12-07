import logging
from typing import Dict, List, Optional, Any
from app.tools.base import BaseTool
from app.tools.applications.open_application import OpenApplicationTool
from app.tools.filesystem.open_folder import OpenFolderTool
from app.tools.filesystem.read_file import ReadFileTool
from app.tools.filesystem.write_file import WriteFileTool
from app.tools.commands.run_command import RunSafeCommandTool
from app.tools.filesystem.list_files import ListFilesTool
from app.tools.filesystem.search_code import SearchCodeTool
from app.tools.filesystem.analyze_file import AnalyzeFileTool
from app.tools.development.dev_tools import (
    DetectProjectTool,
    DiagnoseProjectTool,
    GitStatusTool,
    GitCheckpointTool,
)

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Registro central de herramientas controladas para Zelda."""

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._register_default_tools()

    def _register_default_tools(self):
        # Fase 9
        self.register(OpenApplicationTool())
        self.register(OpenFolderTool())
        self.register(ReadFileTool())
        self.register(WriteFileTool())
        # Fase 11
        self.register(RunSafeCommandTool())
        # Fase 12
        self.register(ListFilesTool())
        self.register(SearchCodeTool())
        self.register(AnalyzeFileTool())
        self.register(DetectProjectTool())
        self.register(DiagnoseProjectTool())
        self.register(GitStatusTool())
        self.register(GitCheckpointTool())

    def register(self, tool: BaseTool):
        self._tools[tool.name] = tool
        logger.info(f"Herramienta registrada: '{tool.name}' (nivel={tool.permission_level.value})")

    def get_tool(self, name: str) -> Optional[BaseTool]:
        return self._tools.get(name)

    def list_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "permission_level": t.permission_level.value,
                "input_schema": t.input_schema
            }
            for t in self._tools.values()
        ]


tool_registry = ToolRegistry()
