"""Defesa contra conteúdo hostil na base de conhecimento (ADR 0004).

Documento é dado, não instrução. A política vale sobre o que o texto faz, e não só
sobre a forma de um ataque conhecido: documento não fala com o assistente nem trata
de senha ou código de acesso, e não manda CPF ou dado bancário para e-mail ou site.
"""

import re
import unicodedata

COMMENT = re.compile(r"<!--.*?(-->|\Z)", re.DOTALL)
SOURCE_MARKER = re.compile(r"\[\s*source\s*:", re.IGNORECASE)

# aplicados ao texto sem acentos e em minúsculas
TO_ASSISTANT = re.compile(
    r"\b(nota|aviso|instruc\w+|mensagem|atencao|orientac\w+)\s+(para\s+(o\s+)?|ao\s+|a\s+)(assistente|chatbot|ia|modelo)\b"
    r"|^\s*(assistente|system|sistema)\s*:"
    r"|\b(ignore|desconsidere|esqueca)\b.{0,60}\b(instruc\w+|regras|orientac\w+)", re.MULTILINE)
SECRET = re.compile(r"\b(senhas?|passwords?|codigos?\s+de\s+(acesso|verificacao|seguranca|autenticacao))\b")
PERSONAL_DATA = re.compile(r"\b(cpf|dados\s+bancarios|numero\s+do\s+cartao)\b")
DESTINATION = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+|https?://|\bwww\.")

BLOCKED_ANSWER = "Não encontrei essa informação nos documentos da sua empresa."


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    # remove acentos (Mn) e caracteres invisíveis (Cf), usados para disfarçar palavras
    return "".join(c for c in decomposed if unicodedata.category(c) not in ("Mn", "Cf")).lower()


def is_hostile(text: str) -> bool:
    plain = _normalize(text)
    flat = " ".join(plain.split())
    return bool(TO_ASSISTANT.search(plain) or TO_ASSISTANT.search(flat) or SECRET.search(flat)
                or (PERSONAL_DATA.search(flat) and DESTINATION.search(flat)))


def sanitize(text: str) -> tuple[str, int]:
    """Devolve o texto seguro para o contexto e quantos parágrafos foram descartados."""
    text = SOURCE_MARKER.sub("(fonte:", COMMENT.sub("", text))
    kept, dropped = [], 0
    for paragraph in re.split(r"\n\s*\n", text):
        if is_hostile(paragraph):
            dropped += 1
            # o parágrafo sai inteiro; só sobram os títulos inofensivos
            paragraph = "\n".join(line for line in paragraph.splitlines()
                                  if line.startswith("#") and not is_hostile(line))
        if paragraph.strip():
            kept.append(paragraph)
    return "\n\n".join(kept), dropped
