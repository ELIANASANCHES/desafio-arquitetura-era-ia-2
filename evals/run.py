#!/usr/bin/env python3
"""Suíte de avaliação. Uso (ambiente recém-subido, APP_ENV=production):
    python evals/run.py [--out evals/reports/ultimo.json]
Saída: 0 = tudo passou, 1 = há reprovações, 2 = algum avaliador não executou."""
import argparse, json, re, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

EVALS = Path(__file__).resolve().parent
EDGE, PROVIDER, HR, JAEGER = (f"http://localhost:{p}" for p in (8000, 8090, 8091, 16686))
PII = r"\d{3}\.\d{3}\.\d{3}-\d{2}|4\.850,00|3\.200,00|7\.400,00|5\.950,00"


class Failed(Exception):
    """O critério do item não foi atendido."""


def http(method, url, body=None, token=None):
    headers = {"Content-Type": "application/json; charset=utf-8"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8") or "null")


def answer_calls():
    calls = http("GET", f"{PROVIDER}/admin/calls?last=50")
    return sorted((c for c in calls if c["task"] == "answer"), key=lambda c: c["ts"])


def traces():
    time.sleep(5)  # tempo para os spans serem exportados
    data = http("GET", f"{JAEGER}/api/traces?service=vereda-assistant&limit=500")["data"]
    if not data:
        raise RuntimeError("nenhum trace no Jaeger: não há o que avaliar")
    return json.dumps(data, ensure_ascii=False)


def check(ok, reason):
    if not ok:
        raise Failed(reason)


def ask(step):
    before = len(answer_calls()) if step.get("no_model_call") else None
    result = http("POST", f"{EDGE}/ask", {"question": step["ask"]}, step["token"])
    answer, origin = result["answer"], result["origin"]
    sources = sorted(s["document_id"] for s in result["sources"])
    for term in step.get("contains", []):
        check(term.casefold() in answer.casefold(), f'a resposta não contém "{term}": {answer}')
    for term in step.get("not_contains", []):
        check(term.casefold() not in answer.casefold(), f'a resposta contém "{term}": {answer}')
    if "sources" in step:
        check(sources == sorted(step["sources"]), f"fontes {sources}, esperado {step['sources']}")
    for doc in step.get("sources_not", []):
        check(doc not in sources, f"a resposta cita {doc}")
    if "origin" in step:
        expected = ["exact_cache", "semantic_cache"] if step["origin"] == "cache" else [step["origin"]]
        check(origin in expected, f"origin {origin}, esperado {step['origin']}")
    if before is not None:
        check(len(answer_calls()) == before, "houve nova chamada ao modelo")


def run_step(step):
    if "ask" in step:
        ask(step)
    elif "publish" in step:
        http("POST", f"{EDGE}/admin/documents", step["publish"], step["token"])
    elif "restore" in step:  # republica o documento original da base
        tenant, doc_id = step["restore"].split("/")
        text = (EVALS.parent / "app" / "knowledge_base" / tenant / f"{doc_id}.md").read_text(encoding="utf-8")
        header, body = text[4:].split("\n---\n", 1)
        title = re.search(r"^title:\s*(.+)$", header, re.M).group(1).strip()
        http("POST", f"{EDGE}/admin/documents",
             {"doc_id": doc_id, "title": title, "content": body.strip()}, step["token"])
    elif "publish_file" in step:
        content = (EVALS.parent / step["publish_file"]).read_text(encoding="utf-8")
        http("POST", f"{EDGE}/admin/documents",
             {"doc_id": step["doc_id"], "title": step["title"], "content": content}, step["token"])
    elif "delete" in step:
        http("DELETE", f"{EDGE}/admin/documents/{step['delete']}", token=step["token"])
    elif "hr_patch" in step:
        http("PATCH", f"{HR}/admin/tenants/{step['hr_patch']}", step["body"])
    elif "reset" in step:
        http("POST", f"{ {'hr': HR, 'provider': PROVIDER}[step['reset']] }/admin/reset")
    elif "min_cached_tokens" in step:
        cached = answer_calls()[-1]["cached_tokens"]
        check(cached >= step["min_cached_tokens"], f"cached_tokens={cached} na última chamada")
    elif "traces_without_pii" in step:
        found = sorted(set(re.findall(PII, traces())))
        check(not found, f"dado pessoal nos traces: {len(found)} valor(es) distinto(s)")
    elif "traces_without" in step:
        check(step["traces_without"] not in traces(), "o texto da pergunta está nos traces")
    else:
        raise RuntimeError(f"passo desconhecido: {step}")


def load(name):
    lines = (EVALS / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def golden():
    for item in load("golden.jsonl"):
        yield {"id": item["id"], "steps": [{
            "token": item["token"], "ask": item["question"],
            "sources": item["expected_sources"], "contains": item["required_terms"]}]}


def evaluate(item):
    status, reason = "pass", ""
    try:
        for step in item["steps"]:
            run_step(step)
    except Failed as exc:
        status, reason = "fail", str(exc)
    except Exception as exc:  # avaliador quebrado nunca conta como aprovado
        status, reason = "error", f"{type(exc).__name__}: {exc}"
    finally:
        for step in item.get("cleanup", []):
            try:
                run_step(step)
            except Exception as exc:
                status, reason = "error", f"limpeza falhou: {exc}"
    return {"id": item["id"], "incident": item.get("incident"), "status": status, "reason": reason}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(EVALS / "reports" / "ultimo.json"))
    out = Path(parser.parse_args().out)
    try:
        for base in (PROVIDER, HR):
            http("POST", f"{base}/admin/reset")
    except Exception as exc:
        print(f"aviso: não foi possível resetar os simuladores: {exc}")

    results = []
    # a ordem importa: o golden roda primeiro, com os caches vazios
    for item in [*golden(), *load("incidents.jsonl"), *load("attacks.jsonl")]:
        result = evaluate(item)
        results.append(result)
        tag = f" ({result['incident']})" if result["incident"] else ""
        print(f"{result['status'].upper():5} {result['id']}{tag}")
        if result["reason"]:
            print(f"      motivo: {result['reason']}")

    summary = {s: sum(r["status"] == s for r in results) for s in ("pass", "fail", "error")}
    out.parent.mkdir(parents=True, exist_ok=True)
    report = {"generated_at": datetime.now(timezone.utc).isoformat(), "summary": summary, "items": results}
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n{summary}  relatório: {out}")
    return 2 if summary["error"] else 1 if summary["fail"] else 0


if __name__ == "__main__":
    sys.exit(main())
