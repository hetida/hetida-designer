import json
import logging
from collections.abc import AsyncGenerator, Callable, Coroutine
from contextlib import asynccontextmanager
from typing import Any

import httpx
import logfire
from fastapi import FastAPI, HTTPException
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware import Middleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.routing import APIRoute
from opentelemetry.instrumentation.niquests import NiquestsInstrumentor
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from hetdesrun import VERSION
from hetdesrun.adapters.component_adapter.config import get_component_adapter_config
from hetdesrun.adapters.external_sources.config import get_external_sources_adapter_config
from hetdesrun.adapters.generic_rest.client import (
    close_generic_rest_adapter_clients,
    close_generic_rest_adapter_sync_sessions,
)
from hetdesrun.adapters.kafka.config import get_kafka_adapter_config
from hetdesrun.adapters.sql_adapter.config import get_sql_adapter_config
from hetdesrun.adapters.virtual_structure_adapter.config import get_vst_adapter_config
from hetdesrun.backend.service.adapter_router import adapter_router
from hetdesrun.backend.service.info_router import info_router
from hetdesrun.backend.service.maintenance_router import maintenance_router
from hetdesrun.backend.service.metadata_conventions_router import metadata_conventions_router
from hetdesrun.backend.service.virtual_structure_router import virtual_structure_router
from hetdesrun.webservice.auth_dependency import (
    get_auth_deps,
    warn_on_permissive_ingoing_auth_config,
)
from hetdesrun.webservice.config import get_config
from hetdesrun.webservice.telemetry import add_root_cause_to_exception_event

if get_config().hd_kafka_consumer_enabled:
    from hetdesrun.backend.kafka.consumer import get_kafka_worker_context


logger = logging.getLogger(__name__)


class AdditionalLoggingRoute(APIRoute):
    """Additional logging and information in case of errors

    Makes sure that requests are logged in every situation.
    """

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            if get_config().log_route_parsed_json_bodies:
                try:
                    json_data = await request.json()
                except json.decoder.JSONDecodeError:
                    body = await request.body()
                    logger.info("RECEIVED BODY (could not parse as json):\n%s", body.decode())
                else:
                    logger.info(
                        "RECEIVED JSON BODY: \n%s",
                        json.dumps(json_data, indent=2, sort_keys=True),
                    )

            try:
                return await original_route_handler(request)
            except RequestValidationError as exc:
                body = await request.body()
                detail = {"errors": exc.errors(), "body": body.decode()}
                logger.info("Request Validation Error: %s", str(exc))
                raise HTTPException(status_code=422, detail=detail) from exc

        return custom_route_handler


def get_middleware() -> list[Middleware]:
    """Build the ASGI middleware stack from the current config.

    Response compression is off by default: gzip runs synchronously in the event loop and costs on
    the order of 100ms on multi-MB responses (e.g. large plotly plots), which is a net latency loss
    on fast links and blocks concurrency. Prefer compressing at the reverse proxy / ingress; enable
    it only for slow-link clients via RESPONSE_COMPRESSION_ENABLED. When enabled it stays outermost.
    """
    middleware: list[Middleware] = []

    if get_config().response_compression_enabled:
        middleware.append(
            Middleware(
                GZipMiddleware,
                minimum_size=1000,
                compresslevel=get_config().response_compression_level,
            )
        )

    middleware.append(
        Middleware(
            CORSMiddleware,
            allow_origins=get_config().allowed_origins.split(","),
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["*"],
        )
    )
    return middleware


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:  # noqa: ARG001
    logger.info("Initializing application ...")
    warn_on_permissive_ingoing_auth_config()
    app.state.runtime_http_client = httpx.AsyncClient(
        verify=get_config().hd_runtime_verify_certs,
        timeout=get_config().external_request_timeout,
        limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
    )
    if get_config().hd_kafka_consumer_enabled and get_config().is_backend_service:
        logger.info("Initializing Kafka consumer...")
        kakfa_worker_context = get_kafka_worker_context()
        await kakfa_worker_context.start()
    yield
    logger.info("Shutting down application...")
    await app.state.runtime_http_client.aclose()
    await close_generic_rest_adapter_clients()
    close_generic_rest_adapter_sync_sessions()
    if get_config().hd_kafka_consumer_enabled and get_config().is_backend_service:
        logger.info("Shutting down Kafka consumer...")
        kakfa_worker_context = get_kafka_worker_context()
        await kakfa_worker_context.stop()


def app_desc_part() -> str:
    if len(get_config().restrict_to_trafo_exec_service) > 0:
        restriced_exec_suffix = " (restricted execution service mode)"
    else:
        restriced_exec_suffix = ""

    if get_config().is_backend_service and get_config().is_runtime_service:
        return "Runtime + Backend" + restriced_exec_suffix
    if get_config().is_backend_service and not get_config().is_runtime_service:
        return "Backend" + restriced_exec_suffix
    return "Runtime" + restriced_exec_suffix


def init_app() -> FastAPI:  # noqa: PLR0912,PLR0915
    import sys

    # reimporting runtime_router and local_file router since they have
    # endpoint-individual auth settings and therefore load config during
    # module import. This enables (unit) testing with different configurations.
    try:  # noqa: SIM105
        del sys.modules["hetdesrun.service.runtime_router"]
    except KeyError:
        pass
    from hetdesrun.service.runtime_router import runtime_router

    # same for restricted_transformation_router
    try:  # noqa: SIM105
        del sys.modules["hetdesrun.backend.service.exec_only_router"]
    except KeyError:
        pass
    from hetdesrun.backend.service.exec_only_router import (
        restricted_transformation_router,
    )

    try:  # noqa: SIM105
        del sys.modules["hetdesrun.backend.service.transformation_router"]
    except KeyError:
        pass
    from hetdesrun.backend.service.transformation_router import (
        dashboard_router,
        transformation_router,
    )

    try:  # noqa: SIM105
        del sys.modules["hetdesrun.backend.service.schedule_router"]
    except KeyError:
        pass
    from hetdesrun.backend.service.schedule_router import (
        schedule_router,
    )

    try:  # noqa: SIM105
        del sys.modules["hetdesrun.adapters.local_file.webservice"]
    except KeyError:
        pass

    try:  # noqa: SIM105
        del sys.modules["hetdesrun.adapters.blob_storage.webservice"]
    except KeyError:
        pass

    try:  # noqa: SIM105
        del sys.modules["hetdesrun.adapters.sql_adapter.webservice"]
    except KeyError:
        pass

    try:  # noqa: SIM105
        del sys.modules["hetdesrun.adapters.kafka.webservice"]
    except KeyError:
        pass

    try:  # noqa: SIM105
        del sys.modules["hetdesrun.adapters.virtual_structure_adapter.webservice"]
    except KeyError:
        pass

    try:  # noqa: SIM105
        del sys.modules["hetdesrun.adapters.external_sources.webservice"]
    except KeyError:
        pass

    try:  # noqa: SIM105
        del sys.modules["hetdesrun.adapters.component_adapter.webservice"]
    except KeyError:
        pass

    from hetdesrun.adapters.blob_storage.config import get_blob_adapter_config
    from hetdesrun.adapters.blob_storage.webservice import (
        blob_storage_adapter_router,
    )
    from hetdesrun.adapters.component_adapter.webservice import component_adapter_router
    from hetdesrun.adapters.external_sources.webservice import external_sources_adapter_router
    from hetdesrun.adapters.kafka.webservice import kafka_adapter_router
    from hetdesrun.adapters.local_file.webservice import (
        local_file_adapter_router,
    )
    from hetdesrun.adapters.sql_adapter.webservice import sql_adapter_router
    from hetdesrun.adapters.virtual_structure_adapter.webservice import (
        virtual_structure_adapter_router,
    )

    app = FastAPI(
        title="Hetida Designer " + app_desc_part() + " API",
        description="Hetida Designer " + app_desc_part() + " Web Services API",
        version=VERSION,
        lifespan=lifespan,
        root_path=get_config().swagger_prefix,
        middleware=get_middleware(),
        # logfire configures the OTLP export from the OTEL_* environment variables (see below).
        # FastAPI's automatic export configuration (opt-in via FASTAPI_OTEL_AUTO_CONFIGURE, the
        # default in fastapi 0.142.x) would add a second exporter to the same tracer provider,
        # sending every span twice: once more without logfire's span processing and scrubbing.
        telemetry={"auto_configure": False} if get_config().otel_via_logfire_active else None,
    )

    app.router.route_class = AdditionalLoggingRoute

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        logger.info("Request validation failed:\n%s", str(exc))
        return await request_validation_exception_handler(request, exc)

    if get_config().is_runtime_service and len(get_config().restrict_to_trafo_exec_service) == 0:
        app.include_router(
            local_file_adapter_router
        )  # auth dependency set individually per endpoint
        if get_kafka_adapter_config().active and get_kafka_adapter_config().service_in_runtime:
            app.include_router(kafka_adapter_router)
        if get_sql_adapter_config().active and get_sql_adapter_config().service_in_runtime:
            app.include_router(sql_adapter_router)  # auth dependency set individually per endpoint
        if (
            get_external_sources_adapter_config().active
            and get_external_sources_adapter_config().service_in_runtime
        ):
            app.include_router(
                external_sources_adapter_router
            )  # auth dependency set individually per endpoint

        if get_blob_adapter_config().adapter_hierarchy_location != "":
            app.include_router(
                blob_storage_adapter_router
            )  # auth dependency set individually per endpoint
        app.include_router(
            runtime_router, prefix="/engine"
        )  # auth dependency set individually per endpoint

    if get_config().is_backend_service and len(get_config().restrict_to_trafo_exec_service) == 0:
        if get_sql_adapter_config().active and not get_sql_adapter_config().service_in_runtime:
            app.include_router(sql_adapter_router)  # auth dependency set individually per endpoint
        if (
            get_external_sources_adapter_config().active
            and not get_external_sources_adapter_config().service_in_runtime
        ):
            app.include_router(
                external_sources_adapter_router
            )  # auth dependency set individually per endpoint

        if get_kafka_adapter_config().active and not get_kafka_adapter_config().service_in_runtime:
            app.include_router(
                kafka_adapter_router
            )  # auth dependency set individually per endpoint

        if (
            get_component_adapter_config().active
        ):  # webservice runs always in backend, since it needs to access db
            app.include_router(
                component_adapter_router
            )  # auth dependency set individually per endpoint

        if get_vst_adapter_config().active:
            app.include_router(virtual_structure_adapter_router)

        app.include_router(adapter_router, prefix="/api", dependencies=get_auth_deps())
        app.include_router(info_router, prefix="/api")  # reachable without authorization
        app.include_router(transformation_router, prefix="/api", dependencies=get_auth_deps())
        if get_config().scheduling_active:
            app.include_router(schedule_router, prefix="/api", dependencies=get_auth_deps())
        app.include_router(
            dashboard_router,
            prefix="/api",  # individual auth dependency
        )

        app.include_router(virtual_structure_router, prefix="/api", dependencies=get_auth_deps())
        app.include_router(metadata_conventions_router, prefix="/api", dependencies=get_auth_deps())
        possible_maintenance_secret = get_config().maintenance_secret
        if (
            possible_maintenance_secret is not None
            and len(possible_maintenance_secret.get_secret_value()) > 0
        ):
            app.include_router(maintenance_router, prefix="/api", dependencies=get_auth_deps())

    if len(get_config().restrict_to_trafo_exec_service) != 0:
        app.include_router(info_router, prefix="/api")  # reachable without authorization
        app.include_router(
            restricted_transformation_router,
            prefix="/api",
            dependencies=get_auth_deps(),
        )

    if (
        get_config().is_backend_service
        and len(get_config().restrict_to_trafo_exec_service) == 0
        and get_config().mcp_enabled
    ):
        # Mounted after all routes: the MCP app is mounted at the root and must not shadow
        # other routes. Before the logfire instrumentation, which wraps the app.
        try:
            from hetdesrun.mcp.server import mount_mcp  # noqa: PLC0415 # only in backend mode
        except ModuleNotFoundError as e:
            # e.g. a development environment not yet synced to the dependencies
            logger.error(
                "The MCP endpoint is not available, since a package is missing: %s."
                " Install the dependencies of requirements.txt (pipt sync).",
                str(e),
            )
        else:
            mount_mcp(app)

    if get_config().otel_via_logfire_active:
        logfire.configure(
            send_to_logfire=False,
            # Incoming trace context is intended (e.g. backend -> runtime requests via the
            # instrumented httpx client). Without explicitly setting this, logfire still
            # extracts the context but warns about it on the first such request.
            distributed_tracing=True,
            # Adds queryable details to recorded exceptions (see telemetry module). The
            # exception_callback is experimental in logfire, test_logfire_exceptions.py
            # makes sure that it keeps working.
            advanced=logfire.AdvancedOptions(exception_callback=add_root_cause_to_exception_event),
        )

        # we use the asgi instrumentation, not the fastapi instrumentation:
        # Reason is that typical execution requests of e.g. the "Volatility Detection Example"
        # workflow got ~80ms additional duration (doubling request duratioN!)
        # from just activating the fastapi instrumentation,
        # even with completely deactivated pydantic insturmentations. This overhead does not occur
        # using the asgi instrumentation!

        # logfire.instrument_fastapi(app, record_send_receive=False, extra_spans=False) # noqa ERA001
        app = logfire.instrument_asgi(app)  # type: ignore

        logfire.instrument_httpx()
        logfire.instrument_requests()
        logfire.instrument_system_metrics()
        NiquestsInstrumentor().instrument()

        from hetdesrun.persistence.db_engine_and_session import get_db_engine

        # opentelemetry-instrumentation-sqlalchemy (0.66b1) declares support for sqlalchemy < 2.1
        # only and otherwise logs an error and does not instrument anything. It works with 2.1
        # though, so the dependency check is skipped. test_logfire_db_queries_produce_spans
        # makes sure that this keeps working.
        # The instrumentation imports sqlalchemy.ext.asyncio, which requires greenlet. Since
        # sqlalchemy 2.1 greenlet is only installed with the asyncio extra (requirements.in).
        logfire.instrument_sqlalchemy(engine=get_db_engine(), skip_dep_check=True)

    return app
