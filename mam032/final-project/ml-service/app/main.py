from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .category_model import predict_category
from .duplicate_matcher import (
    add_ticket_to_index,
    bulk_index,
    find_duplicates,
    get_indexed_ids,
    index_size,
    search_similar_tickets,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Warm the model up BEFORE uvicorn accepts traffic. Previously the first
    # request paid the 30-60 s load cost and the connection was dropped.
    from .embedding import get_model
    get_model().encode(["warmup"])
    print(f"[startup] ready, {index_size()} tickets in index", flush=True)
    yield


app = FastAPI(title="FixMyCampus ML Service", version="1.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CategoryRequest(BaseModel):
    text: str


class AddIndexRequest(BaseModel):
    text: str
    campus: str | None = None
    apartment: str | None = None
    building_no: int | None = None
    ticket_id: int


class TicketItem(BaseModel):
    ticket_id: int
    text: str
    campus: str | None = None
    apartment: str | None = None
    building_no: int | None = None


class ReindexRequest(BaseModel):
    tickets: list[TicketItem] = []


class DuplicateRequest(BaseModel):
    text: str
    campus: str | None = None
    apartment: str | None = None
    building_no: int | None = None


class SimilarRequest(BaseModel):
    query: str
    threshold: float | None = None
    top_k: int | None = None


@app.get("/health")
def health():
    return {"status": "healthy", "service": "ml-service", "index_size": index_size()}


@app.get("/debug-index")
def debug_index():
    return {"indexed_ticket_ids": get_indexed_ids(), "index_size": index_size()}


@app.post("/predict-category")
def predict_category_endpoint(req: CategoryRequest):
    return predict_category(req.text)


@app.post("/add-to-index")
def add_index_endpoint(req: AddIndexRequest):
    add_ticket_to_index(
        text=req.text,
        campus=req.campus,
        apartment=req.apartment,
        building_no=req.building_no,
        ticket_id=req.ticket_id,
    )
    return {"ok": True, "index_size": index_size()}


@app.post("/reindex")
def reindex_endpoint(req: ReindexRequest):
    """Rebuild the whole index from database rows. Called by the backend."""
    count = bulk_index([t.model_dump() for t in req.tickets])
    return {"ok": True, "indexed": count}


@app.post("/find-duplicates")
def duplicates_endpoint(req: DuplicateRequest):
    return {"duplicates": find_duplicates(
        text=req.text,
        campus=req.campus,
        apartment=req.apartment,
        building_no=req.building_no,
    )}


@app.post("/find-similar")
def find_similar_endpoint(req: SimilarRequest):
    results = search_similar_tickets(
        query_text=req.query,
        threshold=req.threshold,
        top_k=req.top_k,
    )
    return {
        "results": results,
        "similar_ticket_ids": [item["ticket_id"] for item in results],
        "count": len(results),
    }
