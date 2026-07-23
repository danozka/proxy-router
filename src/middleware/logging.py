import json
import logging
import traceback
from datetime import datetime, UTC
from types import TracebackType

from context import get_request_id


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        request_id: str = getattr(record, 'request_id', None) or get_request_id()
        payload: dict[str, str] = {
            'ts': datetime.fromtimestamp(timestamp=record.created, tz=UTC).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3],
            'request_id': request_id,
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        if record.exc_info:
            exc_type: type[BaseException]
            exc: BaseException
            tb: TracebackType | None
            exc_type, exc, tb = record.exc_info
            payload['exc_type'] = getattr(exc_type, '__name__')
            payload['exc_message'] = str(exc)
            payload['exc_traceback'] = str(traceback.format_exception(exc_type, exc, tb))
        return json.dumps(obj=payload, ensure_ascii=False)


class RequestIdFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        if not hasattr(record, 'request_id'):
            record.request_id = get_request_id()
        return super().format(record)
