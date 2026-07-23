import contextvars
import uuid

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar('request_id', default='')


def get_request_id() -> str:
    return request_id_var.get() or uuid.uuid4().hex
