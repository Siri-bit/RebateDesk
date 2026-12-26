from typing import Annotated
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .answers import answer
from .intents import mode
from .ledger import ROOT, LIMIT, customers, snapshot, project
from .statement import statement

app = FastAPI(title="RebateDesk", version="1.0.0",
              description="Fictional Indian B2B purchase ledger. All API amounts are integer paise.")
app.mount("/assets", StaticFiles(directory=ROOT / "web"), name="assets")


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=300)


def account(customer: str):
    try:
        return snapshot(customer)
    except KeyError:
        raise HTTPException(404, "Unknown demo customer") from None


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(ROOT / "web/index.html")


@app.get("/api/customers")
def accounts():
    return {"customers": customers(), "mode": mode()}


@app.get("/api/customers/{customer}")
def summary(customer: str):
    return account(customer)


@app.get("/api/customers/{customer}/projection")
def estimate(customer: str, extra: Annotated[int, Query(ge=0, le=LIMIT)]):
    """What-if purchase, in paise. Leaves the ledger untouched."""
    return project(account(customer), extra)


@app.post("/api/customers/{customer}/chat")
def chat(customer: str, message: Message):
    question = " ".join(message.question.split())
    if not question:
        raise HTTPException(422, "Ask a question")
    return answer(account(customer), question)


@app.get("/api/customers/{customer}/statement.pdf", response_class=Response,
         responses={200: {"content": {"application/pdf": {}}}})
def download(customer: str):
    body = statement(account(customer))
    return Response(body, media_type="application/pdf",
                    headers={"Content-Disposition":f'attachment; filename="RebateDesk_{customer}_Q4_2026.pdf"'})
