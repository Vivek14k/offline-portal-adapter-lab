import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Protocol

from portal_adapter_lab.contracts import CaptureStatus, EndpointCapture
from portal_adapter_lab.errors import CaseNotFoundError, EndpointPendingCaptureError


class CaseAdapter(Protocol):
    def get_case(self, case_id: str) -> dict[str, Any]:
        ...


class SandboxCaseAdapter:
    def __init__(self) -> None:
        fixture_path = Path(__file__).parent / "fixtures" / "demo_cases.json"
        fixture_data = json.loads(fixture_path.read_text(encoding="utf-8"))
        cases = fixture_data.get("cases")
        if not isinstance(cases, dict):
            raise ValueError("Synthetic case fixtures must be an object keyed by case ID.")
        self._cases: dict[str, Any] = cases

    def get_case(self, case_id: str) -> dict[str, Any]:
        case = self._cases.get(case_id)
        if case is None:
            raise CaseNotFoundError(case_id)
        return deepcopy(case)


class PendingCaptureCaseAdapter:
    def __init__(self, capture: EndpointCapture) -> None:
        self._capture = capture

    def get_case(self, case_id: str) -> dict[str, Any]:
        if self._capture.status is not CaptureStatus.PENDING_CAPTURE:
            raise ValueError("A verified capture does not imply a live adapter is implemented.")
        raise EndpointPendingCaptureError(self._capture.endpoint_id)
