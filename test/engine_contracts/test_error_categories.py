import pytest
from pydantic import ValidationError

from app.engine_contracts import (
    EngineErrorCategory,
    EngineErrorCode,
    EngineErrorPayload,
    Stage,
)


@pytest.mark.parametrize(
    ("code", "category", "retryable"),
    [
        (EngineErrorCode.INVALID_INPUT, EngineErrorCategory.VALIDATION, False),
        (EngineErrorCode.PROVIDER_TIMEOUT, EngineErrorCategory.TRANSIENT, True),
        (
            EngineErrorCode.PERMANENT_PROVIDER_ERROR,
            EngineErrorCategory.PERMANENT,
            False,
        ),
        (EngineErrorCode.BILLING_REQUIRED, EngineErrorCategory.BILLING, False),
        (EngineErrorCode.CANCELLED, EngineErrorCategory.CANCELLATION, False),
    ],
)
def test_error_category_and_retry_decision_are_explicit(code, category, retryable):
    payload = EngineErrorPayload(
        code=code,
        stage=Stage.VOICE,
        message="Safe message",
        retryable=retryable,
    )

    assert payload.category == category
    assert payload.retryable is retryable


def test_permanent_error_cannot_be_marked_retryable():
    with pytest.raises(ValidationError, match="cannot be retryable"):
        EngineErrorPayload(
            code=EngineErrorCode.PERMISSION_DENIED,
            stage=Stage.EXPORT,
            message="Export is not permitted",
            retryable=True,
        )

