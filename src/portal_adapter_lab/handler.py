import json
import logging
import os
from collections.abc import Mapping
from typing import Any

from portal_adapter_lab.errors import (
    AdapterConfigurationError,
    CaseNotFoundError,
    EndpointPendingCaptureError,
)
from portal_adapter_lab.registry import create_case_adapter

logger = logging.getLogger(__name__)
CASE_ROUTE = "GET /cases/{case_id}"


def _response(status_code: int, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {
            "content-type": "application/json",
            "cache-control": "no-store",
        },
        "body": json.dumps(payload, separators=(",", ":")),
    }


def _log_request(status_code: int, mode: str, outcome: str) -> None:
    logger.info(
        "request_complete",
        extra={"status_code": status_code, "adapter_mode": mode, "outcome": outcome},
    )


def lambda_handler(event: Mapping[str, Any], context: Any) -> dict[str, Any]:
    mode = os.getenv("ADAPTER_MODE", "sandbox")
    request_context = event.get("requestContext")
    request_context = request_context if isinstance(request_context, Mapping) else {}
    http_context = request_context.get("http")
    http_context = http_context if isinstance(http_context, Mapping) else {}
    method = event.get("httpMethod") or http_context.get("method")
    if not isinstance(method, str):
        return _response(400, {"error": "invalid_request", "message": "An HTTP method is required."})
    if method.upper() != "GET":
        return _response(405, {"error": "method_not_allowed"})

    route_key = event.get("routeKey")
    if route_key is not None and route_key != CASE_ROUTE:
        return _response(404, {"error": "route_not_found"})

    path_parameters = event.get("pathParameters")
    path_parameters = path_parameters if isinstance(path_parameters, Mapping) else {}
    case_id = path_parameters.get("case_id")
    if not isinstance(case_id, str) or not case_id.strip():
        return _response(400, {"error": "invalid_request", "message": "A case_id path parameter is required."})

    try:
        adapter = create_case_adapter(mode)
    except AdapterConfigurationError:
        _log_request(500, "invalid", "configuration_error")
        return _response(500, {"error": "adapter_configuration_error"})

    try:
        result = adapter.get_case(case_id)
    except EndpointPendingCaptureError as error:
        _log_request(501, mode, "endpoint_pending_capture")
        return _response(
            501,
            {
                "error": "endpoint_pending_capture",
                "endpoint_id": error.endpoint_id,
                "endpoint_status": "pending_capture",
            },
        )
    except CaseNotFoundError:
        _log_request(404, mode, "fixture_not_found")
        return _response(404, {"error": "case_not_found", "source": "synthetic_fixture"})

    _log_request(200, mode, "synthetic_fixture")
    return _response(200, result)
