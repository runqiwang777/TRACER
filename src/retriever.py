"""本地示例检索、声明重合排除与错误驱动查询。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]*|[0-9]+")
DECLARATION_HEADER_RE = re.compile(
    r"(?ms)^[ \t]*(?:(?:theorem|lemma)[ \t]+[A-Za-z_][A-Za-z0-9_'.]*|example)"
    r"(?P<header>.*?)[ \t]*:="
)
IDENTIFIER_RE = re.compile(r"[^\W\d][\w']*", re.UNICODE)
LEAN_TOKEN_RE = re.compile(r"[^\W\d][\w']*|:=|=>|→|←|↔|∧|∨|¬|≤|≥|≠|\S", re.UNICODE)


@dataclass(frozen=True)
class Example:
    path: str
    tags: tuple[str, ...]
    text: str


def tokenize(text: str) -> set[str]:
    tokens: set[str] = set()
    for match in TOKEN_RE.finditer(text.lower()):
        token = match.group(0)
        tokens.add(token)
        tokens.update(part for part in token.split("_") if part)
    return tokens


def _normalize_header(header: str) -> str:
    """按声明顺序替换绑定名。括号结束后恢复外层环境，保留自由变量。"""
    tokens = LEAN_TOKEN_RE.findall(header)
    output = tokens.copy()
    pairs = {"(": ")", "{": "}", "[": "]", "⟨": "⟩"}
    serial = 0

    def bind(start, end):
        nonlocal serial
        names = {}
        for index in range(start, end):
            output[index] = f"@{serial}"
            serial += 1
            if tokens[index] != "_":
                names[tokens[index]] = output[index]
        return names

    def names_end(start):
        while start < len(tokens) and IDENTIFIER_RE.fullmatch(tokens[start]):
            start += 1
        return start

    def scan(i, env, closing=None, mode="body"):
        while i < len(tokens):
            token = tokens[i]
            if token == closing:
                return i + 1
            if token in {"∀", "∃"}:
                mode = "quantifier"
            elif token in pairs:
                # (x y : T) 的类型在旧环境中解释，随后才引入 x、y。
                end = names_end(i + 1)
                if (mode != "body" and token in "({" and end > i + 1
                        and end < len(tokens) and tokens[end] == ":"):
                    names = bind(i + 1, end)
                    i = scan(end + 1, env.copy(), pairs[token])
                    env.update(names)
                else:
                    i = scan(i + 1, env.copy(), pairs[token])
                continue
            elif mode == "quantifier" and IDENTIFIER_RE.fullmatch(token):
                end = names_end(i)
                names = bind(i, end)
                # ∀ x : T, ... 中的 T 可能包含外层同名变量。
                if end < len(tokens) and tokens[end] == ":":
                    end = scan(end + 1, env.copy(), ",")
                    mode = "body"
                elif end < len(tokens) and tokens[end] not in {"(", "{", "["}:
                    mode = "body"
                env.update(names)
                i = end
                continue
            elif token in {":", ","}:
                mode = "body"
            elif i == 0 or tokens[i - 1] != ".":
                output[i] = env.get(token, token)
            i += 1
        return i

    scan(0, {}, mode="header")
    return " ".join(output)


def normalized_declarations(text: str) -> set[str]:
    """比较声明的规范化文本，仅处理常见声明参数和量词语法。"""
    return {
        _normalize_header(match.group("header"))
        for match in DECLARATION_HEADER_RE.finditer(text)
    }


def find_retrieval_leaks(benchmarks: list[tuple[str, str]], examples: list[Example]) -> list[dict[str, str]]:
    """返回与冻结题目声明相同（允许变量改名）的检索示例。"""

    benchmark_by_declaration: dict[str, set[str]] = {}
    for benchmark_id, declaration in benchmarks:
        for text in normalized_declarations(declaration):
            benchmark_by_declaration.setdefault(text, set()).add(benchmark_id)
    leaks: list[dict[str, str]] = []
    for example in examples:
        for text in normalized_declarations(example.text):
            for benchmark_id in sorted(benchmark_by_declaration.get(text, set())):
                leaks.append({"benchmark_id": benchmark_id, "example_path": example.path})
    return leaks


def load_examples(root: Path) -> list[Example]:
    examples: list[Example] = []
    for path in sorted(root.glob("*.lean")):
        text = path.read_text(encoding="utf-8")
        tag_line = next((line for line in text.splitlines() if line.startswith("-- tags:")), "")
        tags = tuple(tag_line.removeprefix("-- tags:").strip().split())
        examples.append(Example(path.name, tags, text))
    return examples


def statement_signatures(text: str) -> set[str]:
    """提取忽略声明种类、名称、注释和空白后的命题签名。"""

    signatures: set[str] = set()
    cleaned = re.sub(r"(?m)--.*$", "", text)
    pattern = re.compile(r"(?s)\b(?:theorem|lemma)\s+[A-Za-z_][A-Za-z0-9_.]*\s*(.*?):=|\bexample\s+(.*?):=")
    for match in pattern.finditer(cleaned):
        statement = next((group for group in match.groups() if group is not None), "")
        signature = re.sub(r"\s+", "", statement)
        if signature:
            signatures.add(signature)
    return signatures


def diagnostic_query(theorem: str, diagnostic: dict, raw: str = "") -> tuple[str, str]:
    """抽取上一轮错误与目标；返回可记录的查询及单独加权的错误词。"""
    from provider import redact_sensitive_text
    from leancapsule.privacy import redact_text

    category = diagnostic.get("category", "no_feedback")
    if category in {"ok", "no_feedback"}:
        return theorem, ""
    details = "\n".join(str(error.get("message", "")) for error in diagnostic.get("errors", []))
    # 原始诊断的续行包含 expected type 和 ⊢ 目标，不能仅保留首行。
    focus = redact_text(redact_sensitive_text(f"{category}\n{details}\n{raw}"))[:2400]
    return theorem + "\n当前错误与目标：\n" + focus, focus


def retrieve(query: str, examples: list[Example], top_k: int = 2, *, target: str | None = None, focus: str = "") -> list[dict[str, object]]:
    query_tokens = tokenize(query)
    query_statements = normalized_declarations(target if target is not None else query)
    literal_statements = statement_signatures(target if target is not None else query)
    focus_tokens = tokenize(focus)
    ranked: list[tuple[float, Example]] = []
    for example in examples:
        if query_statements & normalized_declarations(example.text):
            continue
        if literal_statements & statement_signatures(example.text):
            # 条件 C 不能把同一命题及其完整答案作为检索增益证据。
            continue
        candidate_tokens = tokenize(" ".join(example.tags) + " " + example.text)
        overlap = query_tokens & candidate_tokens
        score = len(overlap) / max(1, len(query_tokens))
        score += 2 * len(focus_tokens & candidate_tokens) / max(1, len(focus_tokens))
        if score > 0:
            ranked.append((score, example))
    ranked.sort(key=lambda item: (-item[0], item[1].path))
    return [
        {
            "path": example.path,
            "score": round(score, 4),
            "tags": list(example.tags),
            "snippet": example.text[:500],
        }
        for score, example in ranked[:top_k]
    ]
