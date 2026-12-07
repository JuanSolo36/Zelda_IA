import os
import sys
import time
import asyncio
import subprocess
import threading
import logging
from typing import Optional, Callable, Dict, Any

from app.commands.types import (
    CommandDefinition,
    CommandExecutionRecord,
    CommandState,
    CommandOutputChunk,
)
from app.commands.sandbox import CommandSandbox
from app.commands.output import CommandOutputBuffer
from app.commands.registry import command_registry
from app.api.websocket import ws_manager

logger = logging.getLogger(__name__)


class SafeProcessRunner:
    """Ejecutor de procesos seguro con `shell=False`, streaming asíncrono y terminación de árbol de procesos en Windows."""

    def __init__(self):
        self._current_process: Optional[subprocess.Popen] = None
        self._current_record: Optional[CommandExecutionRecord] = None
        self._output_buffer: Optional[CommandOutputBuffer] = None
        self._is_cancelling: bool = False
        self._lock = asyncio.Lock()

    @property
    def is_running(self) -> bool:
        return self._current_process is not None and self._current_process.poll() is None

    def get_current_record(self) -> Optional[CommandExecutionRecord]:
        return self._current_record

    def _broadcast_event(self, event_type: str, data: Dict[str, Any]):
        """Transmite un evento WebSocket a los clientes de forma segura."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(ws_manager.broadcast(event_type, data))
        except Exception:
            pass

    async def execute(
        self,
        record: CommandExecutionRecord,
        definition: CommandDefinition,
        on_chunk: Optional[Callable[[CommandOutputChunk], None]] = None
    ) -> CommandExecutionRecord:
        """Ejecuta un comando validado con aislamiento de sandbox, streaming y timeout."""
        async with self._lock:
            if self.is_running:
                raise RuntimeError("Ya existe un proceso de comando en ejecución. Espera a que termine.")

            self._current_record = record
            self._is_cancelling = False
            self._output_buffer = CommandOutputBuffer(max_bytes=definition.max_output_bytes)

            executable_path = command_registry.resolve_executable(definition.executable_type)
            if not executable_path:
                record.state = CommandState.FAILED
                record.error = f"No se pudo resolver el ejecutable para '{definition.executable_type}'"
                return record

            # Preparar argumentos separados y entorno seguro
            cmd_args = [executable_path] + list(definition.fixed_args)
            env = CommandSandbox.build_minimal_env(
                working_directory=record.working_directory,
                project_type=definition.allowed_project_types[0] if definition.allowed_project_types else None
            )

            record.state = CommandState.STARTING
            start_dt = time.time()
            record.started_at = None

            logger.info(f"Iniciando proceso: {' '.join(cmd_args)} en '{record.working_directory}'")

            # Emisión de evento WebSocket
            self._broadcast_event("command.started", {
                "execution_id": record.id,
                "command_id": record.command_id,
                "working_directory": record.working_directory,
                "state": record.state.value
            })

            creation_flags = 0
            if os.name == "nt":
                creation_flags = subprocess.CREATE_NEW_PROCESS_GROUP

            try:
                # shell=False estricto obligatorio
                self._current_process = subprocess.Popen(
                    cmd_args,
                    cwd=record.working_directory,
                    env=env,
                    shell=False,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                    creationflags=creation_flags
                )

                record.pid = self._current_process.pid
                record.state = CommandState.RUNNING
                logger.info(f"Proceso iniciado exitosamente (PID={record.pid})")

                # Hilos para drenaje de stdout y stderr
                def read_stream(stream, stream_name: str):
                    try:
                        for line in iter(stream.readline, ''):
                            if self._is_cancelling:
                                break
                            if not line:
                                break
                            chunk, truncated = self._output_buffer.append(stream_name, line)
                            if on_chunk and not self._is_cancelling:
                                on_chunk(chunk)
                            if not self._is_cancelling:
                                self._broadcast_event(f"command.{stream_name}", {
                                    "execution_id": record.id,
                                    "stream": stream_name,
                                    "text": chunk.text,
                                    "line_number": chunk.line_number,
                                    "truncated": truncated
                                })
                    except Exception as ex:
                        logger.debug(f"Error leyendo {stream_name}: {ex}")
                    finally:
                        stream.close()

                stdout_thread = threading.Thread(target=read_stream, args=(self._current_process.stdout, "stdout"), daemon=True)
                stderr_thread = threading.Thread(target=read_stream, args=(self._current_process.stderr, "stderr"), daemon=True)
                stdout_thread.start()
                stderr_thread.start()

                # Espera con timeout asíncrono
                timeout = definition.timeout_seconds
                loop = asyncio.get_running_loop()

                def wait_process():
                    return self._current_process.wait(timeout=timeout)

                try:
                    exit_code = await loop.run_in_executor(None, wait_process)
                    stdout_thread.join(timeout=2.0)
                    stderr_thread.join(timeout=2.0)
                except subprocess.TimeoutExpired:
                    logger.warning(f"Proceso (PID={record.pid}) excedió el timeout de {timeout}s.")
                    await self.cancel(cancelled_by="TIMEOUT")
                    record.state = CommandState.TIMEOUT
                    record.error = f"El comando superó el tiempo límite permitido de {timeout} segundos."
                    self._broadcast_event("command.timeout", {
                        "execution_id": record.id,
                        "timeout_seconds": timeout
                    })
                    return record

                # Finalización normal
                end_time = time.time()
                record.duration_ms = round((end_time - start_dt) * 1000, 2)
                record.exit_code = exit_code
                record.stdout_lines = self._output_buffer.stdout_lines
                record.stderr_lines = self._output_buffer.stderr_lines
                record.output_truncated = self._output_buffer.output_truncated

                if self._is_cancelling:
                    record.state = CommandState.CANCELLED
                elif exit_code == 0:
                    record.state = CommandState.COMPLETED
                else:
                    record.state = CommandState.FAILED
                    record.error = f"El comando finalizó con código de error {exit_code}."

                self._broadcast_event("command.completed" if record.state == CommandState.COMPLETED else "command.failed", {
                    "execution_id": record.id,
                    "state": record.state.value,
                    "exit_code": record.exit_code,
                    "duration_ms": record.duration_ms,
                    "truncated": record.output_truncated
                })

                return record

            except Exception as e:
                logger.error(f"Fallo durante la ejecución del proceso: {e}")
                record.state = CommandState.FAILED
                record.error = str(e)
                self._broadcast_event("command.failed", {
                    "execution_id": record.id,
                    "error": str(e)
                })
                return record
            finally:
                self._current_process = None

    async def cancel(self, cancelled_by: str = "user") -> bool:
        """Cancela el proceso activo y todo su árbol de procesos hijos en Windows."""
        if not self.is_running or not self._current_process:
            return False

        self._is_cancelling = True
        pid = self._current_process.pid
        logger.warning(f"Cancelando proceso y subprocesos (PID={pid}, solicitado por '{cancelled_by}')")

        if self._current_record:
            self._current_record.state = CommandState.CANCELLING
            self._current_record.cancelled_by = cancelled_by

        self._broadcast_event("command.cancelled", {
            "execution_id": self._current_record.id if self._current_record else None,
            "pid": pid,
            "cancelled_by": cancelled_by
        })

        # 1. En Windows, terminar árbol completo con taskkill /F /T /PID
        if os.name == "nt" and pid:
            try:
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(pid)],
                    capture_output=True,
                    shell=False,
                    timeout=5
                )
            except Exception as e:
                logger.debug(f"Fallo al ejecutar taskkill: {e}")

        # 2. Fallback estándar terminate() / kill()
        try:
            self._current_process.terminate()
            await asyncio.sleep(0.5)
            if self._current_process.poll() is None:
                self._current_process.kill()
        except Exception as e:
            logger.debug(f"Fallo en kill directo: {e}")

        if self._current_record:
            self._current_record.state = CommandState.CANCELLED
            if self._output_buffer:
                self._current_record.stdout_lines = self._output_buffer.stdout_lines
                self._current_record.stderr_lines = self._output_buffer.stderr_lines

        self._current_process = None
        return True


safe_process_runner = SafeProcessRunner()
