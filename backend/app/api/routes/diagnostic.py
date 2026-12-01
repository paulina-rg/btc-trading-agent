"""No runtime executor is installed by default; injection is internal only."""

from fastapi import APIRouter, Request

from app.api.routes.auth import parse
from app.core.security import reject
from app.schemas.auth import EmptyRequest

router = APIRouter(prefix="/llm/diagnostic", tags=["private diagnostic"])


@router.post("/propose")
def propose(request: Request):
    parse(request, EmptyRequest)
    state = request.app.state.security
    if state.executor is None:
        reject(request, 503, "diagnostic_disabled")
    if not state.diagnostic_lock.acquire(blocking=False):
        reject(request, 503, "diagnostic_busy")
    try:
        # Lazy imports: no context/client/model initialization at app startup.
        from app.llm.diagnostics import cases
        from app.llm.errors import Failure, LLMError
        from app.llm.grounded_reasons import validate
        from app.llm.tools import NAMES, execute
        from app.schemas.decision import LLMProposal

        context = cases()[0][1]
        try:
            result = state.executor(context)
            proposal = LLMProposal.model_validate(result)
            validate(
                proposal.model_dump_json(),
                context,
                {name: execute(name, context) for name in NAMES},
            )
            return {
                "diagnostic_only": True,
                "profile": "qwen3-4b-2048-grounded-v1",
                "proposal": proposal.model_dump(mode="json"),
            }
        except LLMError as error:
            status = 504 if error.failure in (Failure.TIMEOUT, Failure.BUDGET) else 502
            if error.failure in (Failure.UNAVAILABLE, Failure.BUSY, Failure.RESOURCE):
                status = 503
            reject(request, status, "diagnostic_failure")
        except Exception:
            reject(request, 502, "diagnostic_invalid")
    finally:
        state.diagnostic_lock.release()
