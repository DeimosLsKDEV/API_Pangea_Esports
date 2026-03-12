import structlog
import sys
import time
import traceback

from fastapi import Request, Response
from pyinstrument import Profiler
from pyinstrument.renderers.html import HTMLRenderer
from pyinstrument.renderers.speedscope import SpeedscopeRenderer
from starlette.middleware.base import BaseHTTPMiddleware


class PyInstrumentProfiling(BaseHTTPMiddleware):
    def __init__(
            self,
            app,
            active_profiling: bool,
            profile_format: str,
    ):
        super().__init__(app)
        self.active_profiling = active_profiling
        self.profile_format = profile_format


    async def dispatch(self, request: Request, call_next):
        """Profile the current request

        Taken from https://pyinstrument.readthedocs.io/en/latest/guide.html#profile-a-web-request-in-fastapi
        with small improvements.

        """
        # we map a profile type to a file extension, as well as a pyinstrument profile renderer
        profile_type_to_ext = {"html": "html", "speedscope": "speedscope.json"}
        profile_type_to_renderer = {
            "html": HTMLRenderer,
            "speedscope": SpeedscopeRenderer,
        }

        # if the `profile=true` HTTP query argument is passed, we profile the request
        if request.query_params.get("profile", self.active_profiling):

            # The default profile format is speedscope
            profile_type = request.query_params.get("profile_format", self.profile_format)

            # we profile the request along with all additional middlewares, by interrupting
            # the program every 1ms1 and records the entire stack at that point
            with Profiler(interval=0.001, async_mode="enabled") as profiler:
                await call_next(request)

            # we dump the profiling into a file
            extension = profile_type_to_ext[profile_type]
            renderer = profile_type_to_renderer[profile_type]()
            with open(f"profile.{extension}", "w") as out:
                out.write(profiler.output(renderer=renderer))

        # Proceed without profiling
        return await call_next(request)


def _extract_exception_details(e: Exception):
    tb = traceback.extract_tb(e.__traceback__)
    if tb:
        last_frame = tb[-1]
        return {
            "exc_filename": last_frame.filename,
            "exc_lineno": last_frame.lineno,
            "exc_func_name": last_frame.name
        }
    return {
        "exc_filename": "unknown",
        "exc_lineno": 0,
        "exc_func_name": "unknown"
    }


def _log_request_failure(request: Request, e: Exception, duration_ms: float):
    # In production (JSON logs), log the error explicitly.
    # In local dev (tty), skip logging here to avoid double tracebacks (uvicorn already shows the traceback).
    if sys.stderr.isatty():
        return

    logger = structlog.get_logger()
    exc_details = _extract_exception_details(e)
    
    logger.error(
        "request_failed",
        http_method=request.method,
        url=str(request.url),
        duration_ms=duration_ms,
        exc_info=True,
        # Use specific keys for exception origin to avoid collision/overwriting by CallsiteParameterAdder
        **exc_details
    )


def _log_request_success(request: Request, response: Response, duration_ms: float):
    # In production, log the request completion.
    # In dev (TTY), skip to avoid duplicate access logs (Uvicorn handles it).
    if sys.stderr.isatty():
        return

    logger = structlog.get_logger()
    url = str(request.url)
    route_path = request.scope.get("route").path if request.scope.get("route") else url

    logger.info(
        "request_processed",
        http_method=request.method,
        url=url,
        route_path=route_path,
        status_code=response.status_code,
        duration_ms=duration_ms,
    )


async def logging_middleware(request: Request, call_next) -> Response:
    structlog.contextvars.clear_contextvars()
    start_time = time.perf_counter_ns()
    
    try:
        response = await call_next(request)
    except Exception as e:
        process_time = time.perf_counter_ns() - start_time
        _log_request_failure(request, e, round(process_time / 1_000_000, 2))
        raise e

    process_time = time.perf_counter_ns() - start_time
    _log_request_success(request, response, round(process_time / 1_000_000, 2))
    
    return response
