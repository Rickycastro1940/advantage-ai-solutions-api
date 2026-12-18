"""Independent public Advantage AI Solutions service information API."""
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from retrieval import KNOWLEDGE, answer_question
from assistant_preview import router as preview_router

ASSETS = Path(__file__).with_name("assets")
app = FastAPI(
    title="Advantage AI Solutions — Public Service API",
    version="1.0.0",
    description="Public, source-grounded answers about Advantage AI Solutions. Uses curated retrieval, not a generative model. No accounts, chat storage or booking actions.",
    contact={"name": "Advantage AI Solutions", "url": "https://advantageaisolutions.pro/contact", "email": "info@advantageaisolutions.pro"},
    redoc_url=None,
)
app.add_middleware(CORSMiddleware,
    allow_origins=["https://advantageaisolutions.pro", "https://www.advantageaisolutions.pro"],
    allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
)


BOUNDED_POST_PATHS = {"/chat", "/preview/assistant", "/preview/leads", "/preview/calendly/webhook"}


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"].rstrip("/") not in BOUNDED_POST_PATHS or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        limit = 65536 if scope["path"].rstrip("/") == "/preview/calendly/webhook" else 8192
        body = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            body.extend(event.get("body", b""))
            if len(body) > limit:
                from fastapi.responses import JSONResponse
                return await JSONResponse({"detail": "Request body too large."}, status_code=413)(scope, receive, send)
            if not event.get("more_body", False):
                break
        delivered = False

        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)


app.add_middleware(BodyLimit)


class ChatRequest(BaseModel):
    message: str = Field(min_length=3, max_length=1000, description="A question about Advantage's services. Do not include confidential information.")

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Enter a question with at least 3 non-space characters.")
        return value


class Source(BaseModel):
    title: str
    url: str


class ChatResponse(BaseModel):
    business: str
    answer: str
    supported: bool
    mode: str
    sources: list[Source]
    contact_url: str
    knowledge_reviewed_on: str


@app.middleware("http")
async def public_safety_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path in ("/", "/chat", "/health") or request.url.path.startswith("/preview/"):
        response.headers["Cache-Control"] = "no-store"
    if request.url.path in ("/", "/preview/demo"):
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
    return response


@app.get("/", include_in_schema=False)
def homepage():
    return FileResponse(ASSETS / "index.html")


@app.get("/assets/{filename}", include_in_schema=False)
def asset(filename: str):
    if filename not in {"style.css", "app.js", "preview.js", "preview.css"}:
        raise HTTPException(status_code=404, detail="Asset not found")
    return FileResponse(ASSETS / filename)


@app.get("/health", tags=["Status"])
def health():
    return {"status": "ok", "business": KNOWLEDGE["business"], "version": app.version,
            "mode": "curated_retrieval", "knowledge_reviewed_on": KNOWLEDGE["reviewed_on"]}


@app.get("/services", tags=["Knowledge"])
def services():
    """Read the exact public information used to answer questions."""
    return {"business": KNOWLEDGE["business"], "reviewed_on": KNOWLEDGE["reviewed_on"],
            "source_note": KNOWLEDGE["source_note"],
            "services": [{k: t[k] for k in ("id", "title", "answer", "url")} for t in KNOWLEDGE["topics"]]}


@app.post("/chat", response_model=ChatResponse, tags=["Service assistant"])
def chat(body: ChatRequest):
    """Retrieve an answer with source links. This endpoint does not contact a model, store conversations, send messages or create appointments."""
    return answer_question(body.message)


app.include_router(preview_router)
