import logging
import json
import re
import sys
from datetime import datetime, timezone
from app.core.config import settings

# Sensitive key redaction patterns
REDACT_KEYS = {"password", "password_hash", "access_token", "token", "authorization", "secret", "api_key", "llm_api_key"}
REDACT_PATTERN = re.compile(r'("(?:password|password_hash|access_token|token|authorization|secret|api_key)"\s*:\s*")([^"]+)(")', re.IGNORECASE)
QUERY_TOKEN_PATTERN = re.compile(r'([?&](?:token|access_token|api_key)=)([^&\s]+)', re.IGNORECASE)

class SensitiveDataFilter(logging.Filter):
    """Redact sensitive fields from log messages and extras."""
    def filter(self, record):
        if isinstance(record.msg, str):
            record.msg = REDACT_PATTERN.sub(r'\1[REDACTED]\3', record.msg)
            record.msg = QUERY_TOKEN_PATTERN.sub(r'\1[REDACTED]', record.msg)
        return True

class StructuredJsonFormatter(logging.Formatter):
    """Format log records as structured JSON string."""
    def format(self, record):
        log_obj = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "environment": settings.RISOLVE_ENV,
        }
        
        # Attach correlation ID if available
        request_id = getattr(record, "request_id", None)
        if request_id:
            log_obj["request_id"] = request_id

        # Attach extra contextual fields
        for key in ("transaction_id", "case_id", "user_id", "operation", "duration_ms", "actor_type", "error_code"):
            val = getattr(record, key, None)
            if val is not None:
                log_obj[key] = val

        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)

        # Redact sensitive values in dict output
        for k in log_obj:
            if k.lower() in REDACT_KEYS and isinstance(log_obj[k], str):
                log_obj[k] = "[REDACTED]"

        return json.dumps(log_obj)


def setup_logging():
    """Configure system-wide structured logging."""
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Clear existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)
    handler.addFilter(SensitiveDataFilter())

    if settings.RISOLVE_ENV.lower() in ("production", "staging"):
        handler.setFormatter(StructuredJsonFormatter())
    else:
        # Development readable format with correlation support
        fmt = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s")
        handler.setFormatter(fmt)

    root_logger.addHandler(handler)

setup_logging()
logger = logging.getLogger("risolve")
