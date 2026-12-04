import json
import logging
import os
import unittest
from unittest.mock import patch

from portal_adapter_lab.handler import lambda_handler


class LambdaHandlerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.environment = patch.dict(os.environ, {"ADAPTER_MODE": "sandbox"})
        self.environment.start()
        self.addCleanup(self.environment.stop)

    @staticmethod
    def event(
        case_id: str | None = "DEMO-CASE-001",
        *,
        method: str = "GET",
        route_key: str = "GET /cases/{case_id}",
    ) -> dict[str, object]:
        path_parameters = {"case_id": case_id} if case_id is not None else None
        return {
            "httpMethod": method,
            "routeKey": route_key,
            "pathParameters": path_parameters,
            "requestContext": {"requestId": "synthetic-request-id"},
        }

    @staticmethod
    def payload(response: dict[str, object]) -> dict[str, object]:
        return json.loads(response["body"])  # type: ignore[arg-type]

    def test_sandbox_returns_only_the_synthetic_fixture(self) -> None:
        response = lambda_handler(self.event(), None)
        body = self.payload(response)

        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(body["source"], "synthetic_fixture")
        self.assertEqual(body["court"], "Synthetic Court Alpha")
        self.assertIn("not a live case", body["status"])

    def test_http_api_v2_event_shape_is_supported(self) -> None:
        event = {
            "routeKey": "GET /cases/{case_id}",
            "requestContext": {"http": {"method": "GET"}},
            "pathParameters": {"case_id": "DEMO-CASE-001"},
        }

        response = lambda_handler(event, None)

        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(self.payload(response)["source"], "synthetic_fixture")

    def test_live_mode_refuses_unverified_endpoint(self) -> None:
        with patch.dict(os.environ, {"ADAPTER_MODE": "live"}):
            response = lambda_handler(self.event(), None)

        body = self.payload(response)
        self.assertEqual(response["statusCode"], 501)
        self.assertEqual(body["error"], "endpoint_pending_capture")
        self.assertEqual(body["endpoint_status"], "pending_capture")
        self.assertNotIn("case", body)

    def test_missing_case_id_is_a_client_error(self) -> None:
        response = lambda_handler(self.event(case_id=None), None)

        self.assertEqual(response["statusCode"], 400)
        self.assertEqual(self.payload(response)["error"], "invalid_request")

    def test_unknown_fixture_is_not_replaced_with_sample_success(self) -> None:
        response = lambda_handler(self.event(case_id="NOT-IN-FIXTURES"), None)

        self.assertEqual(response["statusCode"], 404)
        self.assertEqual(self.payload(response)["error"], "case_not_found")

    def test_non_get_method_is_rejected(self) -> None:
        response = lambda_handler(self.event(method="POST"), None)

        self.assertEqual(response["statusCode"], 405)
        self.assertEqual(self.payload(response)["error"], "method_not_allowed")

    def test_unknown_route_is_rejected(self) -> None:
        response = lambda_handler(self.event(route_key="POST /cases/{case_id}"), None)

        self.assertEqual(response["statusCode"], 404)
        self.assertEqual(self.payload(response)["error"], "route_not_found")

    def test_invalid_mode_is_a_configuration_error_not_sandbox_fallback(self) -> None:
        with patch.dict(os.environ, {"ADAPTER_MODE": "synthetic-secret-value"}):
            with self.assertLogs("portal_adapter_lab.handler", level=logging.INFO) as captured:
                response = lambda_handler(self.event(), None)

        self.assertEqual(response["statusCode"], 500)
        self.assertEqual(self.payload(response)["error"], "adapter_configuration_error")
        self.assertNotIn("synthetic-secret-value", "\n".join(captured.output))

    def test_request_logs_do_not_include_case_ids_or_authorization_headers(self) -> None:
        event = self.event(case_id="PRIVATE-CASE-991")
        event["headers"] = {"authorization": "Bearer synthetic-secret-value"}

        with self.assertLogs("portal_adapter_lab.handler", level=logging.INFO) as captured:
            lambda_handler(event, None)

        log_output = "\n".join(captured.output)
        self.assertNotIn("PRIVATE-CASE-991", log_output)
        self.assertNotIn("synthetic-secret-value", log_output)

    def test_fixture_mutations_do_not_leak_between_requests(self) -> None:
        first = lambda_handler(self.event(), None)
        first_body = self.payload(first)
        first_body["court"] = "mutated by caller"

        second = lambda_handler(self.event(), None)

        self.assertEqual(self.payload(second)["court"], "Synthetic Court Alpha")
