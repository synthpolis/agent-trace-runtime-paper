"""HTMX app for the Agent Trace Runtime interactive paper."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import web_data

PROJECT_ROOT = Path(__file__).resolve().parents[2]

NAV_ITEMS = [
    ("overview", "Overview"),
    ("results", "Results"),
    ("traces", "Trace Explorer"),
    ("router", "Router Lab"),
    ("openhands", "Agent Shapes"),
    ("paper", "Paper"),
    ("data", "Data Appendix"),
]


def fmt_num(value: Any, digits: int = 0) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "0"
    if math_is_int(number) or digits == 0:
        return f"{number:,.0f}"
    return f"{number:,.{digits}f}"


def math_is_int(value: float) -> bool:
    return abs(value - round(value)) < 0.000001


def fmt_ms(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = 0
    return f"{number:,.0f} ms"


def fmt_pct(value: Any, scale: bool = False) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = 0
    if scale:
        number *= 100
    decimals = 1 if abs(number) >= 10 else 2
    return f"{number:,.{decimals}f}%"


def create_app() -> FastAPI:
    app = FastAPI(title="Agent Trace Runtime Interactive Paper")
    app.mount("/static", StaticFiles(directory=PROJECT_ROOT / "static"), name="static")

    templates = Jinja2Templates(directory=PROJECT_ROOT / "templates")
    templates.env.filters["num"] = fmt_num
    templates.env.filters["ms"] = fmt_ms
    templates.env.filters["pct"] = fmt_pct
    templates.env.globals["nav_items"] = NAV_ITEMS

    def render(request: Request, template: str, **context: Any) -> HTMLResponse:
        return templates.TemplateResponse(request, template, context)

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request) -> HTMLResponse:
        return render(
            request,
            "index.html",
            active="overview",
            report=web_data.public_report(),
            workloads=web_data.workload_stats(),
        )

    @app.get("/partials/overview", response_class=HTMLResponse)
    def overview(request: Request) -> HTMLResponse:
        return render(
            request,
            "partials/overview.html",
            active="overview",
            report=web_data.public_report(),
            workloads=web_data.workload_stats(),
        )

    @app.get("/partials/results", response_class=HTMLResponse)
    def results(
        request: Request,
        focus: str = Query("all", pattern="^(all|vllm|sglang|model|replay)$"),
    ) -> HTMLResponse:
        cards = web_data.benchmark_cards()
        if focus == "vllm":
            cards = [card for card in cards if card["key"].startswith("vllm")]
        elif focus == "sglang":
            cards = [card for card in cards if card["key"].startswith("sglang")]
        return render(
            request,
            "partials/results.html",
            active="results",
            focus=focus,
            cards=cards,
            report=web_data.public_report(),
            models=web_data.model_cards(),
        )

    @app.get("/partials/traces", response_class=HTMLResponse)
    def traces(request: Request) -> HTMLResponse:
        filters = web_data.trace_filter_options()
        result = web_data.filtered_traces()
        return render(
            request,
            "partials/traces.html",
            active="traces",
            filters=filters,
            result=result,
        )

    @app.get("/partials/trace-results", response_class=HTMLResponse)
    def trace_results(
        request: Request,
        q: str = "",
        workload: str = "all",
        trace_class: str = "all",
        outcome: str = "all",
        min_prompt_tokens: int = 0,
        sort: str = "gain",
    ) -> HTMLResponse:
        result = web_data.filtered_traces(
            q=q,
            workload=workload,
            trace_class=trace_class,
            outcome=outcome,
            min_prompt_tokens=min_prompt_tokens,
            sort=sort,
        )
        return render(request, "partials/trace_results.html", result=result)

    @app.get("/partials/trace-detail/{trace_id}", response_class=HTMLResponse)
    def trace_detail(request: Request, trace_id: str) -> HTMLResponse:
        detail = web_data.trace_detail(trace_id)
        return render(request, "partials/trace_detail.html", detail=detail)

    @app.get("/partials/router", response_class=HTMLResponse)
    def router(request: Request) -> HTMLResponse:
        scenario = web_data.router_scenario()
        return render(request, "partials/router.html", active="router", scenario=scenario)

    @app.get("/partials/router-result", response_class=HTMLResponse)
    def router_result(
        request: Request,
        prompt_tokens: int = Query(6400, ge=128, le=32000),
        completion_tokens: int = Query(384, ge=16, le=4096),
        tool_calls: int = Query(5, ge=0, le=32),
        message_count: int = Query(10, ge=1, le=80),
        cache_state: str = Query("warm", pattern="^(warm|cold|none)$"),
    ) -> HTMLResponse:
        scenario = web_data.router_scenario(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            tool_calls=tool_calls,
            message_count=message_count,
            cache_state=cache_state,
        )
        return render(request, "partials/router_result.html", scenario=scenario)

    @app.get("/partials/openhands", response_class=HTMLResponse)
    def openhands(request: Request) -> HTMLResponse:
        view = web_data.openhands_view()
        return render(request, "partials/openhands.html", active="openhands", view=view)

    @app.get("/partials/openhands-results", response_class=HTMLResponse)
    def openhands_results(
        request: Request,
        repo: str = "all",
        sort: str = Query("tokens", pattern="^(tokens|turns|prefill|patch)$"),
    ) -> HTMLResponse:
        return render(request, "partials/openhands_results.html", view=web_data.openhands_view(repo=repo, sort=sort))

    @app.get("/partials/paper", response_class=HTMLResponse)
    def paper(request: Request, section: str = "abstract") -> HTMLResponse:
        return render(
            request,
            "partials/paper.html",
            active="paper",
            section_key=section,
            section=web_data.paper_section(section),
            sections=web_data.paper_sections(),
        )

    @app.get("/partials/paper-section", response_class=HTMLResponse)
    def paper_section(request: Request, section: str = "abstract") -> HTMLResponse:
        return render(
            request,
            "partials/paper_section.html",
            section=web_data.paper_section(section),
        )

    @app.get("/partials/data", response_class=HTMLResponse)
    def data(request: Request) -> HTMLResponse:
        return render(
            request,
            "partials/data.html",
            active="data",
            inventory=web_data.data_inventory(),
            reports=web_data.report_manifest(),
            report=web_data.public_report(),
        )

    @app.get("/api/report")
    def api_report() -> JSONResponse:
        return JSONResponse(web_data.api_bundle())

    return app


app = create_app()
