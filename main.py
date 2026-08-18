from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response


ROUTE_PERMISSIONS: dict[tuple[str, str], set[str]] = {
    ("POST", "/api/v1/orders/assign"): {"DISPATCHER"},
    ("PATCH", "/api/v1/orders/status"): {"DISPATCHER", "DRIVER"},
    ("GET", "/api/v1/orders/track"): {
        "DISPATCHER",
        "DRIVER",
        "CUSTOMER_SUPPORT",
    },
}

REJECTED_RESPONSE = {
    "status": "Rejected",
    "reason": "Unauthorized action for this role",
}


class LogisticsRBACMiddleware(BaseHTTPMiddleware):

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if request.method == "OPTIONS":
            return await call_next(request)

        allowed_roles = ROUTE_PERMISSIONS.get((request.method, request.url.path))
        if allowed_roles is None:
            return await call_next(request)

        role = request.headers.get("X-Role-Identity", "").strip().upper()
        if role not in allowed_roles:
            return JSONResponse(status_code=403, content=REJECTED_RESPONSE)

        return await call_next(request)


app = FastAPI(title="FlashMove Logistics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://driver.flashmove.io",
        "https://hub.flashmove.io",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type", "X-Role-Identity"],
)
app.add_middleware(LogisticsRBACMiddleware)


@app.post("/api/v1/orders/assign")
async def assign_order() -> dict[str, str]:
    return {"message": "Order assigned successfully"}


@app.patch("/api/v1/orders/status")
async def update_order_status() -> dict[str, str]:
    return {"message": "Order status updated successfully"}


@app.get("/api/v1/orders/track")
async def track_order() -> dict[str, str]:
    return {"message": "Order tracking information retrieved"}
