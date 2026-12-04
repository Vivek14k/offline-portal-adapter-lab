import os

from portal_adapter_lab.adapters import CaseAdapter, PendingCaptureCaseAdapter, SandboxCaseAdapter
from portal_adapter_lab.contracts import CaptureStatus, get_endpoint_capture
from portal_adapter_lab.errors import AdapterConfigurationError


def create_case_adapter(mode: str | None = None) -> CaseAdapter:
    selected_mode = (mode if mode is not None else os.getenv("ADAPTER_MODE", "sandbox")).strip().lower()
    if selected_mode == "sandbox":
        return SandboxCaseAdapter()
    if selected_mode == "live":
        capture = get_endpoint_capture("case_lookup")
        if capture.status is not CaptureStatus.PENDING_CAPTURE:
            raise AdapterConfigurationError("A verified capture does not imply a live adapter is implemented.")
        return PendingCaptureCaseAdapter(capture)
    raise AdapterConfigurationError(f"Unsupported adapter mode: {selected_mode!r}.")
