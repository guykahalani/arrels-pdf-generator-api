"""Bounded, strict UTF-8 JSON decoding shared by guide HTTP endpoints."""

import json
from email.message import Message

from fastapi import Request
from starlette.requests import ClientDisconnect

from app.api.errors import HttpRequestError


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError("Nonfinite JSON constant")


def _decode(body):
    value = json.loads(
        body.decode("utf-8"), object_pairs_hook=_unique_object, parse_constant=_invalid_constant
    )
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            item.encode("utf-8")  # Reject lone surrogate escapes as well as invalid input bytes.
        elif isinstance(item, dict):
            pending.extend(item.keys())
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return value


async def read_guide_json(request: Request) -> object:
    media = Message()
    media["content-type"] = request.headers.get("content-type", "")
    charset = media.get_param("charset", "utf-8")
    if (
        media.get_content_type() != "application/json"
        or str(charset).strip('"').lower() not in {"utf-8", "utf8"}
        or request.headers.get("content-encoding", "identity").lower() != "identity"
    ):
        raise HttpRequestError(
            415, "UNSUPPORTED_MEDIA_TYPE", "Send uncompressed application/json encoded as UTF-8."
        )
    limit = request.app.state.settings.max_request_bytes
    declared = request.headers.get("content-length")
    if declared is not None:
        try:
            declared = declared.strip()
            if not declared.isascii() or not declared.isdigit():
                raise ValueError("Invalid length")
            declared = int(declared)
        except ValueError:
            raise HttpRequestError(
                400, "MALFORMED_REQUEST", "Supply a valid Content-Length header."
            ) from None
        if declared > limit:
            raise HttpRequestError(
                413, "REQUEST_TOO_LARGE", "Request body exceeds the configured byte limit."
            )
    body = bytearray()
    try:
        async for chunk in request.stream():
            if len(body) + len(chunk) > limit:
                raise HttpRequestError(
                    413, "REQUEST_TOO_LARGE", "Request body exceeds the configured byte limit."
                )
            body.extend(chunk)
    except ClientDisconnect:
        raise HttpRequestError(
            400, "MALFORMED_REQUEST", "The request body was not received completely."
        ) from None
    if declared is not None and declared != len(body):
        raise HttpRequestError(
            400, "MALFORMED_REQUEST", "Content-Length does not match the received body."
        )
    try:
        return _decode(body)
    except ValueError, UnicodeError, RecursionError:
        raise HttpRequestError(
            400,
            "MALFORMED_JSON",
            "Supply one valid UTF-8 JSON document without duplicate keys or nonfinite numbers.",
        ) from None
