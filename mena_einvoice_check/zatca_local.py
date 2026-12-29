"""Offline ZATCA Phase 2 tail-preserving C14N11 InvoiceHash & Base64 TLV QR decoder."""
from __future__ import annotations

import base64
import copy
import hashlib
from typing import Any

from lxml import etree

NS = {
    "ext": "urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
    "ds": "http://www.w3.org/2000/09/xmldsig#",
}

TAG_LABELS = {
    1: "sellerName",
    2: "vatRegistrationNumber",
    3: "timestamp",
    4: "invoiceTotalWithVat",
    5: "vatTotal",
    6: "invoiceHash",
    7: "ecdsaSignature",
    8: "ecdsaPublicKey",
    9: "zatcaCaSignature",
}


def _remove_preserving_tail(el: etree._Element) -> None:
    parent = el.getparent()
    if parent is None:
        return
    prev = el.getprevious()
    if el.tail:
        if prev is not None:
            prev.tail = (prev.tail or "") + el.tail
        else:
            parent.text = (parent.text or "") + el.tail
    parent.remove(el)


def compute_zatca_hash(xml_bytes: bytes) -> dict[str, Any]:
    """Compute tail-preserving C14N11 SHA-256 Base64 digest matching ZATCA Java SDK 238-R3.4.8."""
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    root = etree.fromstring(xml_bytes, parser=parser)
    cloned = copy.deepcopy(root)
    for xp in (
        ".//ext:UBLExtensions",
        "./cac:Signature",
        "./cac:AdditionalDocumentReference[normalize-space(cbc:ID)='QR']",
    ):
        for el in cloned.xpath(xp, namespaces=NS):
            _remove_preserving_tail(el)
    c14n = etree.tostring(cloned, method="c14n", exclusive=False, with_comments=False)
    c14n = c14n.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    computed = base64.b64encode(hashlib.sha256(c14n).digest()).decode("ascii")
    xml_digests = root.xpath(".//ds:Reference[@Id='invoiceSignedData']/ds:DigestValue/text()", namespaces=NS)
    xml_digest = "".join(xml_digests[0].split()) if xml_digests else None
    return {
        "computedInvoiceHash": computed,
        "xmlDigestValue": xml_digest,
        "matchesXmlDigest": (computed == xml_digest) if xml_digest else None,
    }


def decode_qr_tlv(qr_b64: str) -> dict[str, Any]:
    """Decode ZATCA Phase 1/2 Base64 TLV QR string (Tags 1–9)."""
    raw = base64.b64decode("".join(qr_b64.strip().split()), validate=True)
    tags: dict[str, Any] = {}
    tag_nums: list[int] = []
    idx = 0
    while idx < len(raw):
        if idx + 2 > len(raw):
            raise ValueError(f"Truncated TLV header at byte {idx}")
        tag, length = raw[idx], raw[idx + 1]
        end = idx + 2 + length
        if end > len(raw):
            raise ValueError(f"TLV Tag {tag} declares {length} bytes, only {len(raw) - (idx + 2)} remain")
        val = raw[idx + 2 : end]
        tag_nums.append(tag)
        label = TAG_LABELS.get(tag, f"tag_{tag}")
        if tag in {6, 7, 8, 9}:
            try:
                tags[label] = val.decode("ascii")
            except UnicodeDecodeError:
                tags[label] = base64.b64encode(val).decode("ascii")
        else:
            tags[label] = val.decode("utf-8")
        idx = end
    return {
        "phase": "phase2" if any(t >= 6 for t in tag_nums) else "phase1",
        "tagCount": len(tag_nums),
        "tagNumbers": tag_nums,
        "tags": tags,
    }


def extract_qr_from_xml(xml_bytes: bytes) -> str:
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    root = etree.fromstring(xml_bytes, parser=parser)
    nodes = root.xpath(
        "cac:AdditionalDocumentReference[normalize-space(cbc:ID)='QR']/cac:Attachment/cbc:EmbeddedDocumentBinaryObject/text()",
        namespaces=NS,
    )
    if not nodes:
        raise ValueError("No embedded QR node found in XML")
    return nodes[0].strip()
