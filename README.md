# Offline Portal Adapter Lab

A small, offline-only Python project demonstrating a fail-closed adapter boundary, synthetic fixtures, an API Gateway proxy handler, and an AWS Lambda deployment template.

**No court, tribunal, GST, or other government portal is contacted.** The repository contains no real portal URLs, credentials, captured requests, or response samples. The `case_lookup` upstream contract is explicitly `pending_capture`; live mode returns HTTP 501 instead of guessing a request or response shape.

## What it demonstrates

- An adapter interface with a fixture-backed sandbox and a live-mode boundary that refuses unverified access.
- A Lambda handler compatible with API Gateway REST and HTTP API proxy events.
- A SAM template for Lambda and API Gateway. Its route requires AWS IAM authorization and returns synthetic data only.
- Offline tests for success, missing fixtures, unsupported methods, pending captures, configuration errors, and secret-safe logs.
- A capture contract that requires method, path, response schema, and an evidence reference before an endpoint can be marked `verified`.

## Run offline

Requires Python 3.10 or later; there are no runtime dependencies.

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

Invoke the handler directly from Python:

```powershell
$env:PYTHONPATH = "src"
python -c "from portal_adapter_lab.handler import lambda_handler; print(lambda_handler({'httpMethod':'GET','routeKey':'GET /cases/{case_id}','pathParameters':{'case_id':'DEMO-CASE-001'}}, None))"
```

The default `ADAPTER_MODE` is `sandbox`. Set it to `live` to verify that the application returns `501 endpoint_pending_capture`. Any other value is a configuration error; it never falls back to sandbox.

## AWS template

The SAM template uses Python 3.12, a five-second timeout, 128 MB memory, CloudWatch log retention, and an API Gateway REST route protected by `AWS_IAM`. The Lambda role has basic logging permissions only; this project has no upstream credentials or Secrets Manager integration to configure. **This repository has not been deployed to AWS.**

With AWS SAM CLI and Docker installed:

```powershell
sam validate --lint --template-file template.yaml
sam build --template-file template.yaml
sam deploy --guided --capabilities CAPABILITY_IAM
```

The template's default mode remains `sandbox`. Deployment is not evidence of a live portal integration. Local unit tests do not validate AWS IAM policies or replace a real deployment review.

## Capture and safety boundaries

Only investigate a portal when you have authorization. If a permitted capture is later added:

1. Redact cookies, authorization headers, CSRF values, OTPs, captcha material, personal data, and other secrets before saving or sharing any HAR-derived fixture.
2. Record only observed facts and sanitized evidence references; do not infer missing request fields or response schemas.
3. Keep the endpoint `pending_capture` until the request and response have been verified outside the browser.
4. Keep read-only lookups separate from irreversible actions. This project has no filing or submission route.

This repository is a learning scaffold, not a claim of experience with live Indian court or GST portals, OTP/captcha handling, AWS Secrets Manager, or production AWS deployment.
