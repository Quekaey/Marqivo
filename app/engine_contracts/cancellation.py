"""Cooperative cancellation contract shared by stage adapters."""

from typing import Protocol

from .errors import EngineError, EngineErrorCode, EngineErrorPayload
from .models import Stage


class CancellationSignal(Protocol):
    def is_cancelled(self) -> bool: ...


class NeverCancelled:
    def is_cancelled(self) -> bool:
        return False


NEVER_CANCELLED = NeverCancelled()


def raise_if_cancelled(signal: CancellationSignal, stage: Stage) -> None:
    if signal.is_cancelled():
        raise EngineError(
            EngineErrorPayload(
                code=EngineErrorCode.CANCELLED,
                stage=stage,
                message=f"{stage.value.capitalize()} stage was cancelled",
                retryable=False,
            )
        )

