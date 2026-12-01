from .audit import set_request_context, clear_request_context


class AuditRequestMiddleware:
    """Attach current request user/IP/path for model signal audit logging."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        set_request_context(request)
        try:
            response = self.get_response(request)
        finally:
            clear_request_context()
        return response
