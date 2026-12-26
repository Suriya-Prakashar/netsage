import json
import logging
from time import perf_counter
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .db import get_db
from .models import AgentRun, User
from .security import admin_user

log = logging.getLogger("netsage")
log.setLevel(logging.INFO)
log.addHandler(logging.StreamHandler())


def setup(app: FastAPI):
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        request_id, start, status = uuid4().hex, perf_counter(), 500
        try:
            response = await call_next(request)
            status = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            log.info(json.dumps({"request_id": request_id, "method": request.method,
                                 "path": request.url.path, "status": status,
                                 "ms": int((perf_counter() - start) * 1000)}))

    @app.get("/metrics")
    def metrics(db: Session = Depends(get_db), _: User = Depends(admin_user)):
        rows = db.execute(select(AgentRun.agent_name, func.count(), func.avg(AgentRun.latency_ms))
                          .group_by(AgentRun.agent_name)).all()
        return [{"agent": name, "runs": runs, "avg_ms": round(float(ms or 0))}
                for name, runs, ms in rows]
