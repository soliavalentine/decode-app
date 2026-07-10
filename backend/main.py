import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.analyze import router as analyze_router

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Validate required env vars at startup
    if not os.environ.get("GROQ_API_KEY"):
        raise RuntimeError("GROQ_API_KEY environment variable is not set")
    yield


app = FastAPI(
    title="Decode API",
    description="JD bias analysis via dual pipeline: rule-based + Gemini API",
    version="0.1.0",
    lifespan=lifespan,
)

allowed_origins = os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

app.include_router(analyze_router)


@app.get("/health")
def health():
    return {"status": "ok"}
