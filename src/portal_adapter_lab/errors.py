class CaseNotFoundError(LookupError):
    """Raised when a case ID is absent from the synthetic fixture set."""


class AdapterConfigurationError(ValueError):
    """Raised when the requested adapter mode is unsupported or unavailable."""


class EndpointPendingCaptureError(RuntimeError):
    def __init__(self, endpoint_id: str) -> None:
        super().__init__(f"Endpoint {endpoint_id!r} is pending capture.")
        self.endpoint_id = endpoint_id
