"""CLI entrypoint for mena-einvoice-check."""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.request
from pathlib import Path

from mena_einvoice_check.zatca_local import compute_zatca_hash, decode_qr_tlv, extract_qr_from_xml

DEFAULT_ENDPOINT = "https://aditya-mulawarman--mena-asean-einvoice-validator.apify.actor/validate"


def cmd_hash(args: argparse.Namespace) -> int:
    data = Path(args.file).read_bytes()
    out = compute_zatca_hash(data)
    print(json.dumps(out, indent=2))
    return 0 if out["matchesXmlDigest"] is not False else 1


def cmd_qr(args: argparse.Namespace) -> int:
    target = args.target
    if Path(target).is_file():
        qr_b64 = extract_qr_from_xml(Path(target).read_bytes())
    else:
        qr_b64 = target
    out = decode_qr_tlv(qr_b64)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    token = os.environ.get("APIFY_TOKEN", "")
    endpoint = args.endpoint or DEFAULT_ENDPOINT
    if not token:
        print(
            "APIFY_TOKEN is not set. Set it to run the full 6-regime Schematron + Auto-Fix audit.\n"
            "Free tier includes $5 credit (~415 invoices); demo {} is $0.\n"
            "Get a token at https://apify.com/aditya.mulawarman/mena-asean-einvoice-validator",
            file=sys.stderr,
        )
        return 2

    if args.demo or not args.file:
        payload = {"profile": args.profile, "autoFix": args.auto_fix}
    else:
        fp = Path(args.file)
        if fp.suffix.lower() == ".pdf":
            payload = {
                "profile": args.profile,
                "documentFormat": "pdf",
                "contentBase64": base64.b64encode(fp.read_bytes()).decode("ascii"),
                "autoFix": args.auto_fix,
            }
        else:
            payload = {
                "profile": args.profile,
                "content": fp.read_text(encoding="utf-8"),
                "autoFix": args.auto_fix,
            }

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read().decode("utf-8"))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result.get("verdict") == "ALLOW" else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="mena-einvoice-check",
        description="Free local ZATCA C14N11 hash & QR TLV CLI + cloud 6-regime Schematron & Auto-Fix validator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_hash = sub.add_parser("hash", help="Compute tail-preserving ZATCA C14N11 SHA-256 InvoiceHash offline.")
    p_hash.add_argument("file", help="Path to ZATCA UBL XML invoice.")
    p_hash.set_defaults(func=cmd_hash)

    p_qr = sub.add_parser("qr", help="Decode ZATCA Phase 1/2 Base64 TLV QR (Tags 1–9) offline.")
    p_qr.add_argument("target", help="Base64 QR string or path to XML invoice.")
    p_qr.set_defaults(func=cmd_qr)

    p_val = sub.add_parser(
        "validate",
        help="Run full 6-regime Schematron + XSD + crypto + math + optional Auto-Fix via Apify Cloud API.",
    )
    p_val.add_argument("file", nargs="?", default="", help="Path to XML, JSON, or PDF/A-3 invoice.")
    p_val.add_argument("--profile", default="auto", choices=["auto", "zatca_phase2", "pint_ae", "pint_om", "myinvois", "pint_sg", "pint_my", "pint_sg_my"])
    p_val.add_argument("--auto-fix", action="store_true", help="Repair rounding, totals, and ZATCA hash/QR.")
    p_val.add_argument("--demo", action="store_true", help="Run the free $0 synthetic ZATCA Phase 2 demo.")
    p_val.add_argument("--endpoint", default="", help="Override validator endpoint URL.")
    p_val.set_defaults(func=cmd_validate)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
