# EventQR Local Test Console

This is an independent, local-only interface. It does not import HTML from `web/checkin`, use GitHub Pages, or require a frontend build/install.

## Run on Windows

Open PowerShell at the repository root and run:

```powershell
Set-Location .\web\eventqr-local
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" .\server.py
```

If Python 3.12 is available on `PATH`, `python .\server.py` also works. Open `http://127.0.0.1:8765`.

The server binds only to `127.0.0.1` (there is no host override). It serves the page and proxies only these operations to the configured AWS API:

- `GET /stats?eventId=...`
- `POST /events`
- `POST /register`
- `POST /checkin`
- `POST /tickets/{ticketId}/revoke`
- `GET /tickets/{ticketId}/qr`
- `OPTIONS /register` (through local `GET /api/server-time` to read API Gateway's `Date` header)

The proxy forwards an optional Bearer token entered by the user, but does not persist or log it. Do not use a token unless the corresponding API route is confirmed to have the intended authorizer. The proxy host is fixed to the EventQR API in `us-east-1`; it does not accept arbitrary target URLs.

## API and admin limitations

`POST /events` uses the user-confirmed live `EventQRAdminAuthorizer` on Lambda `eventqr-admin-auth`. The Week 3 evidence records `POST /tickets/{id}/revoke` integrated with Lambda `eventqr-revoke`, but the route's Authorizer association is not available in the local source/evidence. The console sends the entered Bearer token on admin requests; verify the revoke route's authorization in API Gateway before using it.

The local proxy is used to avoid browser CORS restrictions while preserving the API responses. The observed preflight permits `content-type` from `http://localhost:8000`; a direct browser request carrying `Authorization` would not be allowed by that preflight. The proxy itself has no CORS requirement because it communicates with AWS server-to-server.

The camera scanner uses the browser's `BarcodeDetector` when available and falls back to the locally bundled `jsQR` 1.4.0 decoder. Camera frames are processed in the browser; the decoder does not upload frames. The revoked-ticket check-in test also downloads the existing QR image through the local proxy and decodes it in memory. The `jsQR` distribution and its Apache-2.0 license are in `vendor/`.

## Event and ticket times

The admin form has only event start and event end date/time fields, both interpreted as `Asia/Ho_Chi_Minh` (UTC+07:00). It rejects a past start, requires the end to be later than the start, and updates the end field's minimum when the start changes. The register Lambda stores `startAt`/`startEpoch` and `endAt`/`endEpoch` on the event item. These are ordinary DynamoDB item attributes; the table partition key and indexes do not change.

The registration form only sends `eventId`, attendee name, and email. The register Lambda sets `issuedAt` from its server clock and copies the event's `endEpoch` into the ticket's `expiresAt`; it ignores any client-supplied expiry. An event end earlier than `issuedAt` prevents ticket issuance. Older event records without `endEpoch` are rejected with `EVENT_END_TIME_NOT_CONFIGURED`; this code does not infer a ticket expiry for them.

The generate-QR Lambda continues signing the persisted ticket expiry, and the check-in Lambda validates the expiry embedded in the HMAC-signed QR and returns HTTP 410 for an expired ticket. Existing tickets and signatures are not rewritten. The UI displays returned issue/expiry times in `Asia/Ho_Chi_Minh` and hides the QR when timestamps are missing, invalid, or expired. For real AWS use, deploy the updated register Lambda and verify it returns `issuedAt`, `expiresAt`, and `serverTime`.

## Data handling

- The page does not store tokens, QR payloads, or API responses in local storage.
- QR payloads are kept in page memory only and are masked in the manual input.
- The proxy suppresses access logs and limits the forwarded routes, request body size, and response size.
- Registration can create a persistent ticket and trigger asynchronous QR/SNS work. Only use an approved test event and email address.
