# mena-einvoice-check

Lightweight Python CLI for **MENA & ASEAN e-invoice debugging**:

- **100% free & offline** (no token needed):
  - `hash`: exact tail-preserving C14N11 SHA-256 `InvoiceHash` verified byte-for-byte against ZATCA Java SDK `238-R3.4.8`
  - `qr`: decode ZATCA Phase 1/2 Base64 TLV QR payloads (Tags 1–9) from a string or XML file
- **Full 6-regime cloud validation + Auto-Fix** (`APIFY_TOKEN`, `$0` demo on `--demo`, `$0.012/invoice` after `$5` free Apify credit):
  - Saudi ZATCA Phase 2 (`3.4.9`), **UAE PINT-AE (`2026.11`)**, **Oman PINT-OM (`1.0.2`)**, Malaysia LHDN MyInvois (`v1.0–1.3`), Peppol PINT MY (`1.3.2`), and Singapore InvoiceNow **PINT SG (`1.5.0`)**

## Install

```bash
pip install git+https://github.com/adityamulawarman/mena-einvoice-check.git
```

## Usage

```bash
# 1. Free offline ZATCA C14N11 InvoiceHash check (no API key needed)
mena-einvoice-check hash invoice.xml

# 2. Free offline ZATCA QR TLV decoder (accepts XML path or Base64 string)
mena-einvoice-check qr invoice.xml

# 3. Full 6-regime Schematron + XSD + Math + Auto-Fix audit
export APIFY_TOKEN="your_token"
mena-einvoice-check validate --demo
mena-einvoice-check validate invoice.xml --profile auto --auto-fix
```

## Resources
- Hosted API & MCP Server: https://apify.com/aditya.mulawarman/mena-asean-einvoice-validator
- 10 Free Buggy Test Samples (Apache-2.0): https://github.com/adityamulawarman/mena-asean-einvoice-bug-samples

## License
Apache-2.0
