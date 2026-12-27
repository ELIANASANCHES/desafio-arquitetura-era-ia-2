#!/usr/bin/env python3
"""Gate pareado: roda a suíte e compara item a item com a baseline v1.
Uso (ambiente recém-subido): python evals/gate.py    Saída: 0 = aprovado, 1 = reprovado."""
import json, subprocess, sys
from pathlib import Path

EVALS = Path(__file__).resolve().parent
BASELINE = EVALS / "baselines" / "v1-baseline.json"
REPORT = EVALS / "reports" / "gate.json"


def reject(reason):
    print(f"gate: REPROVADO ({reason})")
    sys.exit(1)


def items(path):
    return {i["id"]: i for i in json.loads(path.read_text(encoding="utf-8"))["items"]}


def main():
    REPORT.unlink(missing_ok=True)  # um relatório antigo nunca vale como resultado
    code = subprocess.run([sys.executable, str(EVALS / "run.py"), "--out", str(REPORT)]).returncode
    if code not in (0, 1, 2):
        reject(f"a suíte terminou com código {code}")
    try:
        baseline, current = items(BASELINE), items(REPORT)
    except Exception as exc:
        reject(f"relatório ou baseline ilegível: {exc}")
    if not current:
        reject("a suíte não executou nenhum item")

    print("\n--- comparação com a baseline ---")
    failures = 0
    for item_id in list(current) + [i for i in baseline if i not in current]:
        before = baseline.get(item_id, {}).get("status", "novo").upper()
        item = current.get(item_id)
        if item is None:
            blocked, now, reason = True, "AUSENTE", "item da baseline não foi executado"
            incident = baseline[item_id].get("incident")
        else:
            now, reason, incident = item["status"].upper(), item["reason"], item.get("incident")
            blocked = (now == "ERROR"
                       or (now == "FAIL" and (incident is not None or before != "FAIL")))
        failures += blocked
        tag = f" ({incident})" if incident else ""
        print(f"{'REPROVA' if blocked else 'ok':7} {item_id}{tag}  baseline: {before}  agora: {now}")
        if blocked:
            print(f"        motivo: {reason}")

    if failures:
        reject(f"{failures} item(ns) reprovado(s)")
    print(f"gate: APROVADO ({len(current)} itens)")


if __name__ == "__main__":
    main()
