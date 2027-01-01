"""Loopback-only viewer for an existing audit snapshot."""
import argparse
import json
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import HTMLResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .evidence import evidence_graph, impact
from .report import render
from .requests_csv import checklist


def create_app(folder):
    report = json.loads((Path(folder) / "report.json").read_text(encoding="utf8"))
    graph = evidence_graph(report)
    app = FastAPI(title="Battery DPP Gap Auditor", version="0.3.0", docs_url=None, redoc_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    @app.get("/", response_class=HTMLResponse)
    def dashboard():
        return render(report)

    @app.get("/api/audit")
    def snapshot():
        return report

    @app.get("/api/fields/{key}")
    def field(key: str):
        if key not in report["fields"]:
            raise HTTPException(404, "Unknown data point")
        return report["fields"][key]

    @app.get("/api/impact")
    def document_impact(document: str):
        try:
            return impact(graph, document)
        except KeyError:
            raise HTTPException(404, "No extracted claims for this document") from None

    @app.get("/api/evidence.ttl")
    def evidence():
        return Response(graph.serialize(format="turtle"), media_type="text/turtle")

    @app.get("/api/requests.csv")
    def requests():
        return Response(checklist(report).encode("utf-8-sig"), media_type="text/csv",
                        headers={"Content-Disposition": 'attachment; filename="requests.csv"'})

    return app


def main():
    parser = argparse.ArgumentParser(description="Review one trusted local audit")
    parser.add_argument("folder", type=Path, nargs="?", default=Path("out"))
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    uvicorn.run(create_app(args.folder), host="127.0.0.1", port=args.port, access_log=False)
