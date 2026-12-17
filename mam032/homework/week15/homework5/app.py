"""GradeScope prediction API and same-origin browser application."""

import json
from contextlib import asynccontextmanager
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parent


class StudentInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    G1: int = Field(ge=0, le=20)
    G2: int = Field(ge=0, le=20)
    studytime: int = Field(ge=1, le=4)
    failures: int = Field(ge=0, le=3)
    traveltime: int = Field(ge=1, le=4)


@asynccontextmanager
async def lifespan(app):
    app.state.bundle = joblib.load(ROOT / "model/grade_model.joblib")
    app.state.metrics = json.loads((ROOT / "model/metrics.json").read_text())
    yield


app = FastAPI(title="GradeScope", version="1.0.0", lifespan=lifespan)
app.mount("/assets", StaticFiles(directory=ROOT / "assets"), name="assets")


@app.get("/")
def home():
    return FileResponse(ROOT / "assets/index.html")


@app.get("/health")
def health():
    return {"status": "ok", "model": app.state.bundle["name"]}


@app.get("/api/model")
def model_info():
    return app.state.metrics


@app.post("/api/predict")
def predict(data: StudentInput):
    bundle = app.state.bundle
    frame = pd.DataFrame([data.model_dump()], columns=bundle["features"])
    grade = max(0.0, min(20.0, float(bundle["model"].predict(frame)[0])))
    return {
        "prediction": round(grade, 1),
        "scale": 20,
        "model": bundle["name"],
        "note": "Historical estimate, not a guaranteed grade or an assessment of ability.",
    }
