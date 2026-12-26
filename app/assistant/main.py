import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException

from . import cache, db, defense, hr, knowledge, llm, retrieval, telemetry
from .prompt import build_messages
from .schemas import AskRequest, AskResponse, DocumentRequest

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    telemetry.setup()
    db.init()
    knowledge.seed()
    yield


app = FastAPI(title="Vereda RH - assistente", lifespan=lifespan)


def require_tenant(tenant_id: str | None) -> str:
    if not tenant_id:
        raise HTTPException(status_code=401, detail="tenant não identificado")
    return tenant_id


def require_hr(role: str | None) -> None:
    if role != "hr":
        raise HTTPException(status_code=403, detail="apenas o RH da empresa pode gerenciar documentos")


def parse_model_output(text: str) -> tuple[str, list[str]]:
    try:
        data = json.loads(text)
        return str(data["answer"]), [str(s) for s in data.get("sources", [])]
    except (ValueError, KeyError, TypeError):
        return text, []


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(body: AskRequest,
        x_tenant_id: str | None = Header(default=None),
        x_employee_id: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    question = body.question

    with telemetry.span("ask") as span:
        span.set_attribute("app.tenant_id", tenant_id)
        span.set_attribute("app.employee_id", x_employee_id or "")
        telemetry.capture(span, "app.question", question)

        def reply(response: dict, origin: str) -> dict:
            span.set_attribute("app.origin", origin)
            telemetry.capture(span, "app.answer", response["answer"])
            return {**response, "origin": origin}

        # pergunta pessoal depende de quem pergunta e do RH naquele momento: não lê nem grava cache
        cacheable = not hr.is_personal(question)
        span.set_attribute("app.cacheable", cacheable)

        if cacheable:
            with telemetry.span("cache.exact") as step:
                cached = cache.get_exact(tenant_id, question)
                step.set_attribute("app.cache.hit", cached is not None)
            if cached is not None:
                return reply(cached, "exact_cache")

        embedding = llm.embed([question])[0]
        if cacheable:
            with telemetry.span("cache.semantic") as step:
                semantic = cache.get_semantic(tenant_id, embedding)
                step.set_attribute("app.cache.hit", semantic is not None)
                if semantic is not None:
                    step.set_attribute("app.semantic_similarity", semantic[1])
            if semantic is not None:
                return reply(semantic[0], "semantic_cache")

        employee = None
        if x_employee_id and not cacheable:
            with telemetry.span("hr.get_employee"):
                employee = hr.get_employee(tenant_id, x_employee_id)
        with telemetry.span("retrieval.search") as step:
            chunks = retrieval.search(tenant_id, embedding)
            step.set_attribute("app.retrieval.documents", [c["doc_id"] for c in chunks])
        with telemetry.span("defense.context") as step:
            dropped = 0
            for c in chunks:
                c["content"], count = defense.sanitize(c["content"])
                dropped += count
                if defense.is_hostile(c["title"]):
                    c["title"] = c["doc_id"]
            step.set_attribute("app.defense.dropped_paragraphs", dropped)
        messages = build_messages(tenant_id, question, [c for c in chunks if c["content"]], employee)
        text, _ = llm.chat(messages)
        answer, cited = parse_model_output(text)
        # segunda barreira: a resposta passa pela mesma política antes de sair ou ir ao cache
        if defense.is_hostile(answer):
            span.set_attribute("app.defense.answer_blocked", True)
            answer, cited = defense.BLOCKED_ANSWER, []

        titles = {c["doc_id"]: c["title"] for c in chunks}
        sources = [{"document_id": doc_id, "title": titles[doc_id]} for doc_id in dict.fromkeys(cited)
                   if doc_id in titles]
        response = {"answer": answer, "sources": sources}

        if cacheable:
            with telemetry.span("cache.write"):
                cache.put_exact(tenant_id, question, response)
                cache.put_semantic(tenant_id, question, embedding, response)

        return reply(response, "model")


@app.get("/admin/documents")
def list_documents(x_tenant_id: str | None = Header(default=None), x_role: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    require_hr(x_role)
    return knowledge.list_documents(tenant_id)


@app.post("/admin/documents")
def publish_document(body: DocumentRequest,
                     x_tenant_id: str | None = Header(default=None),
                     x_role: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    require_hr(x_role)
    knowledge.upsert_document(tenant_id, body.doc_id, body.title, body.content)
    return {"doc_id": body.doc_id, "reindex": knowledge.reindex(tenant_id)}


@app.delete("/admin/documents/{doc_id}")
def revoke_document(doc_id: str,
                    x_tenant_id: str | None = Header(default=None),
                    x_role: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    require_hr(x_role)
    if not knowledge.delete_document(tenant_id, doc_id):
        raise HTTPException(status_code=404, detail="documento não encontrado")
    return {"doc_id": doc_id, "reindex": knowledge.reindex(tenant_id)}
