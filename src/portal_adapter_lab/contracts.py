import json
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any


class CaptureStatus(str, Enum):
    VERIFIED = "verified"
    PENDING_CAPTURE = "pending_capture"


@dataclass(frozen=True)
class EndpointCapture:
    endpoint_id: str
    status: CaptureStatus
    method: str | None = None
    path: str | None = None
    response_schema: dict[str, Any] | None = None
    evidence_ref: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.endpoint_id, str) or not self.endpoint_id.strip():
            raise ValueError("endpoint_id must not be empty.")
        if not isinstance(self.status, CaptureStatus):
            raise ValueError("status must be a supported CaptureStatus.")
        if self.method is not None and not isinstance(self.method, str):
            raise ValueError("method must be a string or null.")
        if self.path is not None and not isinstance(self.path, str):
            raise ValueError("path must be a string or null.")
        if self.response_schema is not None and not isinstance(self.response_schema, dict):
            raise ValueError("response_schema must be an object or null.")
        if self.evidence_ref is not None and not isinstance(self.evidence_ref, str):
            raise ValueError("evidence_ref must be a string or null.")

        details = (self.method, self.path, self.response_schema, self.evidence_ref)
        if self.status is CaptureStatus.PENDING_CAPTURE and any(value is not None for value in details):
            raise ValueError("Pending endpoints must not contain guessed capture details.")
        if self.status is CaptureStatus.VERIFIED:
            if not self.method or not self.path or not self.response_schema or not self.evidence_ref:
                raise ValueError("Verified endpoints require method, path, response schema, and evidence.")

    @classmethod
    def from_mapping(cls, value: dict[str, Any]) -> "EndpointCapture":
        if not isinstance(value, dict):
            raise ValueError("Each endpoint contract must be an object.")
        try:
            status = CaptureStatus(value["status"])
            endpoint_id = value["endpoint_id"]
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("Endpoint contract requires a known status and endpoint_id.") from error
        if not isinstance(endpoint_id, str):
            raise ValueError("endpoint_id must be a string.")

        response_schema = value.get("response_schema")
        if response_schema is not None and not isinstance(response_schema, dict):
            raise ValueError("response_schema must be an object or null.")
        return cls(
            endpoint_id=endpoint_id,
            status=status,
            method=value.get("method"),
            path=value.get("path"),
            response_schema=response_schema,
            evidence_ref=value.get("evidence_ref"),
        )


def load_endpoint_captures() -> tuple[EndpointCapture, ...]:
    contract_path = Path(__file__).parent / "fixtures" / "endpoint_contracts.json"
    data = json.loads(contract_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format_version") != 1:
        raise ValueError("Endpoint contract file must use format version 1.")
    endpoints = data.get("endpoints")
    if not isinstance(endpoints, list) or not endpoints:
        raise ValueError("Endpoint contract file must contain at least one endpoint.")
    captures = tuple(EndpointCapture.from_mapping(endpoint) for endpoint in endpoints)
    endpoint_ids = [capture.endpoint_id for capture in captures]
    if len(endpoint_ids) != len(set(endpoint_ids)):
        raise ValueError("Endpoint contract IDs must be unique.")
    return captures


def get_endpoint_capture(endpoint_id: str) -> EndpointCapture:
    for capture in load_endpoint_captures():
        if capture.endpoint_id == endpoint_id:
            return capture
    raise ValueError(f"No capture contract exists for endpoint {endpoint_id!r}.")
