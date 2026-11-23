"""Cancellation signal backed by a durable stage-command record."""

from .models import CommandStatus
from .sqlite_repository import SQLiteStageCommandRepository


class CommandCancellationSignal:
    def __init__(self, repository: SQLiteStageCommandRepository, command_id: str):
        self._repository = repository
        self._command_id = command_id

    def is_cancelled(self) -> bool:
        record = self._repository.get(self._command_id)
        return record is None or record.status == CommandStatus.CANCELLED
