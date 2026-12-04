import unittest

from portal_adapter_lab.contracts import CaptureStatus, EndpointCapture, load_endpoint_captures


class EndpointCaptureTests(unittest.TestCase):
    def test_repository_contract_marks_unobserved_endpoint_pending(self) -> None:
        captures = load_endpoint_captures()

        self.assertEqual(len(captures), 1)
        self.assertEqual(captures[0].endpoint_id, "case_lookup")
        self.assertIs(captures[0].status, CaptureStatus.PENDING_CAPTURE)
        self.assertIsNone(captures[0].method)
        self.assertIsNone(captures[0].path)
        self.assertIsNone(captures[0].response_schema)
        self.assertIsNone(captures[0].evidence_ref)

    def test_pending_endpoint_rejects_guessed_request_details(self) -> None:
        with self.assertRaisesRegex(ValueError, "must not contain guessed"):
            EndpointCapture(
                endpoint_id="case_lookup",
                status=CaptureStatus.PENDING_CAPTURE,
                method="GET",
            )

    def test_verified_endpoint_requires_captured_evidence_and_schema(self) -> None:
        with self.assertRaisesRegex(ValueError, "require method, path"):
            EndpointCapture(
                endpoint_id="case_lookup",
                status=CaptureStatus.VERIFIED,
                method="GET",
                path="/observed/path",
                response_schema={"type": "object"},
            )

    def test_verified_endpoint_accepts_complete_capture_metadata(self) -> None:
        capture = EndpointCapture(
            endpoint_id="case_lookup",
            status=CaptureStatus.VERIFIED,
            method="GET",
            path="/observed/path",
            response_schema={"type": "object"},
            evidence_ref="sanitized-capture-2025-01",
        )

        self.assertIs(capture.status, CaptureStatus.VERIFIED)
