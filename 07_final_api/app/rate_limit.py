from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

limiter = Limiter(
    key_func=get_remote_address, key_style="endpoint",
    headers_enabled=True, retry_after="delta-seconds",
)


def make_limit(scope, quota):
    async def dispatch(request, handler):
        return await handler(request)

    # SlowAPI registers the decorated function by its module and name.
    dispatch.__name__ = scope
    return limiter.shared_limit(quota, scope=scope)(dispatch)


login_limit = make_limit("login", "10/minute")
refresh_limit = make_limit("refresh", "30/minute")
logout_limit = make_limit("logout", "30/minute")
report_limit = make_limit("report", "15/minute")
upload_limit = make_limit("upload", "20/minute")
api_limit = make_limit("api", "120/minute")


class RateLimitedRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()
        if self.path in ("/auth/token", "/auth/login"):
            limit = login_limit
        elif self.path == "/auth/refresh":
            limit = refresh_limit
        elif self.path == "/auth/session":
            limit = logout_limit
        elif "/reports/" in self.path:
            limit = report_limit
        elif self.methods & {"POST", "PUT"} and (
            "/attachments" in self.path or self.path.endswith("/templates")
        ):
            limit = upload_limit
        else:
            limit = api_limit

        async def route_handler(request):
            return await limit(request=request, handler=handler)

        return route_handler


def register_rate_limit(app):
    app.state.limiter = limiter

    @app.exception_handler(RateLimitExceeded)
    async def limit_exceeded(request, error):
        response = _rate_limit_exceeded_handler(request, error)
        headers = {
            key: value for key, value in response.headers.items()
            if key.lower() == "retry-after" or key.lower().startswith("x-ratelimit-")
        }
        return JSONResponse(
            {"detail": "Слишком много запросов. Повторите попытку позже."},
            status_code=429,
            headers=headers,
        )
