"""Structured logging with automatic PII redaction."""

import logging
from typing import Any

from app.safety.pii import redact_for_logs


class PiiRedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_for_logs(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: redact_for_logs(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    redact_for_logs(a) if isinstance(a, str) else a
                    for a in record.args
                )
        return True


def configure_logging() -> None:
    root = logging.getLogger()
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        root.addHandler(handler)
    root.setLevel(logging.INFO)
    redactor = PiiRedactingFilter()
    for h in root.handlers:
        if not any(isinstance(f, PiiRedactingFilter) for f in h.filters):
            h.addFilter(redactor)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def safe_log_extra(extra: dict[str, Any]) -> str:
    return redact_for_logs(extra)
