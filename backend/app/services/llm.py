from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx

from .rag import format_evidence, format_graph_context


def llm_available() -> bool:
    return bool(os.getenv("DEEPSEEK_API_KEY", "").strip())


def llm_status() -> dict[str, Any]:
    return {
        "enabled": llm_available(),
        "provider": "DeepSeek",
        "model": os.getenv("GRAPHRAG_LLM_MODEL", "deepseek-chat"),
        "mode": "在线生成 + 本地证据兜底" if llm_available() else "本地证据增强",
    }


def call_llm(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.2,
    max_tokens: int = 1400,
    timeout: float = 55.0,
) -> dict[str, Any] | None:
    key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not key:
        return None
    base_url = os.getenv("GRAPHRAG_LLM_BASE_URL", "https://api.deepseek.com").rstrip("/")
    url = f"{base_url}/chat/completions"
    payload = {
        "model": os.getenv("GRAPHRAG_LLM_MODEL", "deepseek-chat"),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, json=payload)
            response.raise_for_status()
            data = response.json()
        content = data["choices"][0]["message"]["content"].strip()
        usage = data.get("usage", {}) or {}
        return {"content": content, "tokens": int(usage.get("total_tokens", 0) or 0)}
    except Exception:
        return None


def _extract_json(text: str) -> Any:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.S)
    try:
        return json.loads(cleaned)
    except Exception:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except Exception:
                return None
        return None


def answer_question(question: str, evidence: list[dict], graph_relations: list[dict], history: list[dict] | None = None) -> dict[str, Any]:
    evidence_text = format_evidence(evidence)
    graph_text = format_graph_context(graph_relations) or "本次未命中可用图谱关系。"
    system = """你是“兔南研究台”的设备知识研究助手。请遵守：
1. 只依据给定证据回答，不编造参数、步骤或结论。
2. 每个关键事实后必须标注对应证据编号，例如 [E1]。
3. 先给直接结论，再用简短条目说明依据；如果证据不足，明确说明缺少什么。
4. 如果图谱关系能补充问题，请说明“关系线索”，但不要把推断写成事实。
5. 使用简洁、可执行的中文，不输出无关寒暄。"""
    user = f"""用户问题：{question}

可引用证据：
{evidence_text}

图谱关系线索：
{graph_text}

请输出 2–5 段或要点式答案，并保留 [E编号] 引用。"""
    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    for item in (history or [])[-6:]:
        if item.get("role") in ("user", "assistant"):
            messages.append({"role": item["role"], "content": item.get("content", "")[:1500]})
    messages.append({"role": "user", "content": user})
    result = call_llm(messages, temperature=0.15, max_tokens=900)
    if result:
        return {"content": result["content"], "tokens": result["tokens"], "source": "deepseek"}
    return {"content": "", "tokens": 0, "source": "fallback"}


def select_skills(question: str, format_name: str = "deep") -> dict[str, Any]:
    skills = {
        "deep": ("证据链核验", "沿文档证据与图谱关系交叉验证，适合机理分析和故障诊断。"),
        "comparison": ("多维对比评估", "按参数、风险、适用条件和维护成本建立对比矩阵。"),
        "decision": ("采购决策简报", "优先提炼符合性、风险和可执行建议，适合选型与采购。"),
    }
    name, desc = skills.get(format_name, skills["deep"])
    if any(word in question for word in ("对比", "比较", "区别", "选型")):
        name, desc = skills["comparison"]
    if any(word in question for word in ("采购", "是否采购", "推荐哪", "选哪款")):
        name, desc = skills["decision"]
    return {"name": name, "reason": desc}


def generate_research_plan(question: str, documents: list[str]) -> list[str]:
    doc_text = "、".join(documents[:6]) if documents else "全部已完成资料"
    return [
        f"锁定资料范围：{doc_text}",
        "围绕研究目标提取参数、故障现象、维护动作和安全约束",
        "沿实体关系扩展到关联设备与上下游部件",
        "登记 E 编号证据并核验每条结论的来源",
        "按所选报告格式生成带引用的研究交付物",
    ]


def generate_research_report(
    question: str,
    title: str,
    report_format: str,
    skill_name: str,
    evidence: list[dict],
    graph_relations: list[dict],
) -> dict[str, Any]:
    evidence_text = format_evidence(evidence)
    graph_text = format_graph_context(graph_relations) or "没有命中图谱关系。"
    format_instructions = {
        "deep": "输出完整专题研究报告，包含：执行摘要、关键发现、证据分析、关系与机制、风险与限制、行动建议、参考资料。",
        "comparison": "输出对比评估报告，包含：评估口径、对比矩阵、逐项证据分析、优缺点、适用条件、结论。",
        "decision": "输出决策简报，包含：建议结论、决策依据、关键风险、核验清单、适用边界、参考资料。",
    }.get(report_format, "输出结构清晰的专题研究报告。")
    system = """你是严谨的专题研究 Agent。只能使用输入证据，不得引入外部事实。
所有关键判断后必须写 [E编号] 引用。报告使用 Markdown，中文，观点明确但保留证据边界。"""
    user = f"""研究主题：{title}
研究问题：{question}
采用方法：{skill_name}
报告要求：{format_instructions}

证据材料：
{evidence_text}

图谱关系：
{graph_text}

请写一份可直接交付的研究报告。最后包含“参考资料”列表，只能列出实际存在的 E 编号。"""
    result = call_llm(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0.25,
        max_tokens=2200,
        timeout=80,
    )
    if result:
        report = result["content"]
        report = _sanitize_citations(report, evidence)
        return {"content": report, "tokens": result["tokens"], "source": "deepseek"}
    return {"content": fallback_research_report(question, title, report_format, evidence, graph_relations), "tokens": 0, "source": "fallback"}


def _sanitize_citations(report: str, evidence: list[dict]) -> str:
    valid_codes = {item["code"] for item in evidence}
    known = set(re.findall(r"\[(E\d+)\]", report))
    for code in known - valid_codes:
        report = report.replace(f"[{code}]", "")
    remaining = set(re.findall(r"\[(E\d+)\]", report))
    if not remaining and evidence:
        appendix = "\n\n### 参考证据\n" + "\n".join(
            f"- [{item['code']}] 《{item['document_name']}》第{item.get('page_no', 1)}页：{item['content'][:120]}..."
            for item in evidence
        )
        report += appendix
    return report


def fallback_research_report(
    question: str,
    title: str,
    report_format: str,
    evidence: list[dict],
    graph_relations: list[dict],
) -> str:
    sources = []
    for item in evidence[:4]:
        quote = re.sub(r"\s+", " ", item["content"]).strip()[:140]
        sources.append(f"- **{item['title']}**：{quote}…… [{item['code']}]")
    relations = [
        f"- **{r['source']} → {r['target']}**：{r['relation_type']}。{r.get('evidence', '')[:110]}"
        for r in graph_relations[:5]
    ]
    return f"""# {title}

## 执行摘要

围绕“{question}”，系统在所选资料中检索到 {len(evidence)} 条可追溯证据，并沿知识图谱扩展验证了 {len(graph_relations)} 条关系线索。以下结论均可在证据编号与原文片段中回查。

## 关键发现

{chr(10).join(sources) if sources else '- 当前资料不足，建议补充设备手册或维护记录。'}

## 关系与机制线索

{chr(10).join(relations) if relations else '- 本次未命中稳定的实体关系线索。'}

## 证据边界

本报告为资料证据驱动结果，不替代设备厂家最终技术文件、现场检测结论与安全负责人审批。若参数、工况或设备版本发生变化，应重新核验。

## 行动建议

1. 优先核对引用证据中的适用型号、工况和阈值条件。
2. 对涉及停送电、带压或旋转部件的操作，执行现场安全规程与双人确认。
3. 将本报告与点检记录、报警记录交叉比对后再做维修或采购决定。

## 参考资料

{chr(10).join(f"- [{item['code']}] 《{item['document_name']}》第{item.get('page_no', 1)}页 · {item['title']}" for item in evidence)}
"""
