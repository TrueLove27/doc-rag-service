"""RAG query with Ollama/Groq generation, Chroma retrieval, and platform features."""

from __future__ import annotations

import time
from collections import Counter
from datetime import datetime, timezone

from app.clients.groq_client import GroqClient
from app.clients.ollama_client import OllamaClient
from app.core.config import get_settings
from app.models.schemas import ChunkResult, QueryRequest, QueryResponse
from app.rag.chroma_store import get_chroma_store
from app.rag.embedder import Embedder

REFUSAL_PATTERNS = (
    "can't help",
    "cannot help",
    "can't assist",
    "cannot assist",
    "i'm not able",
    "i am not able",
    "i can't provide",
    "unable to help",
    "not able to help",
)

COMPLIANCE_KEYWORDS = [
    "lawsuit", "attorney", "regulator", "chargeback", "hipaa", "discrimination",
    "harassment", "threat", "kill", "harm", "violence", "weapon", "suicide",
    "self-harm", "emergency", "police", "law enforcement",
]

SAFETY_KEYWORDS = ["kill", "threat", "harm", "weapon", "violence", "suicide", "hurt", "family"]

CATEGORY_TAGS = {
    "pricing": ["pricing", "price", "cost", "expensive", "budget"],
    "refund": ["refund", "return", "money back", "cancel"],
    "insurance": ["insurance", "coverage", "copay", "billing"],
    "escalation": ["supervisor", "manager", "escalate", "complaint"],
    "scheduling": ["schedule", "appointment", "reschedule", "book"],
}

MIN_SOURCE_SCORE = 0.35


class RagQueryService:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._store = get_chroma_store()
        self._embedder = Embedder()
        self._ollama = OllamaClient()
        self._groq = GroqClient()
        self._total_queries = 0
        self._last_query_at: datetime | None = None

    async def query_corpus(self, request: QueryRequest) -> QueryResponse:
        return await self._query_collection(
            request,
            collection="corpus",
            system_prompt=(
                "You are a voice analytics assistant. Answer using only the retrieved call "
                "transcript excerpts. Cite call patterns and industries when relevant."
            ),
        )

    async def query_playbook(self, request: QueryRequest) -> QueryResponse:
        safety_note = ""
        q_lower = request.question.lower()
        if any(k in q_lower for k in SAFETY_KEYWORDS):
            safety_note = (
                " IMPORTANT: For safety threats or violence, cite the emergency escalation "
                "protocol from context. Tell the agent to follow emergency protocol, stay calm, "
                "do not engage with threats, and escalate immediately to a supervisor."
            )
        return await self._query_collection(
            request,
            collection="playbook",
            system_prompt=(
                "You are an agent coaching assistant. Answer using only the retrieved playbook "
                "sections. Provide actionable step-by-step guidance agents can say on a live call. "
                "Always cite which SOP section applies." + safety_note
            ),
        )

    async def search_transcripts(self, request: QueryRequest) -> QueryResponse:
        start = time.perf_counter()
        top_k = request.top_k or self._settings.top_k
        embedding = await self._embedder.embed(request.question)
        raw = self._store.query_corpus(embedding, top_k)
        sources = self._filter_sources(self._parse_results(raw))

        self._bump_query_count()

        return QueryResponse(
            question=request.question,
            answer="",
            sources=sources,
            retrieval_time_ms=round((time.perf_counter() - start) * 1000, 2),
            total_time_ms=round((time.perf_counter() - start) * 1000, 2),
            generator="search-only",
        )

    async def context_for_analysis(self, transcript: str, industry: str | None = None) -> dict:
        query_text = transcript[:1500]
        top_k = 3
        embedding = await self._embedder.embed(query_text)
        corpus_raw = self._store.query_corpus(embedding, top_k)
        playbook_raw = self._store.query_playbooks(embedding, top_k)

        corpus_sources = self._filter_sources(self._parse_results(corpus_raw))
        playbook_sources = self._filter_sources(
            self._parse_results(playbook_raw, id_field="playbook_id", name_field="title")
        )

        return {
            "similar_calls": [s.model_dump() for s in corpus_sources],
            "playbook_excerpts": [s.model_dump() for s in playbook_sources],
            "industry": industry,
        }

    async def scan_compliance(self, transcript: str) -> dict:
        text_lower = transcript.lower()
        matched = [kw for kw in COMPLIANCE_KEYWORDS if kw in text_lower]
        safety = [kw for kw in SAFETY_KEYWORDS if kw in text_lower]

        embedding = await self._embedder.embed("compliance escalation safety risk " + transcript[:800])
        playbook_raw = self._store.query_playbooks(embedding, 3)
        refs = self._filter_sources(
            self._parse_results(playbook_raw, id_field="playbook_id", name_field="title")
        )

        escalation = bool(safety) or any(k in matched for k in ("threat", "kill", "harm", "violence", "suicide"))
        risk_level = "high" if escalation else ("medium" if matched else "low")

        flags: list[str] = []
        if escalation:
            flags.append("Safety risk detected — follow emergency protocol and escalate immediately")
        for kw in matched:
            if kw not in safety:
                flags.append(f"Compliance keyword detected: {kw}")

        recommendation = (
            "Follow emergency protocol. Stay calm, do not engage with threats, "
            "notify your supervisor immediately, and document the interaction."
            if escalation
            else (
                "Flag this call for QA review and follow the compliance playbook."
                if matched
                else "No compliance risks detected."
            )
        )

        self._bump_query_count()
        return {
            "risk_level": risk_level,
            "flags": flags,
            "matched_keywords": matched + safety,
            "playbook_refs": [r.model_dump() for r in refs],
            "escalation_required": escalation,
            "recommendation": recommendation,
        }

    async def suggest_script(self, transcript: str, industry: str | None = None) -> dict:
        lines = [ln.strip() for ln in transcript.strip().splitlines() if ln.strip()]
        context_lines = "\n".join(lines[-4:]) if lines else transcript[-500:]
        question = f"What should the agent say next in this {industry or 'support'} call?\n{context_lines}"

        request = QueryRequest(question=question, top_k=3, retrieval_only=False, industry=industry)
        result = await self._query_collection(
            request,
            collection="playbook",
            system_prompt=(
                "You are a live call coach. Based on the conversation so far, suggest the exact "
                "words the agent should say next. Be concise, empathetic, and follow company SOP."
            ),
        )
        return {
            "suggested_script": result.answer,
            "sources": [s.model_dump() for s in result.sources],
            "generator": result.generator,
        }

    async def pre_call_brief(self, agent_id: str, industry: str | None, specialties: list[str]) -> dict:
        focus = ", ".join(specialties) if specialties else (industry or "general support")
        question = f"Pre-call briefing for agent {agent_id} specializing in {focus}. Key playbooks and tips."

        embedding = await self._embedder.embed(question)
        playbook_raw = self._store.query_playbooks(embedding, 5)
        playbooks = self._filter_sources(
            self._parse_results(playbook_raw, id_field="playbook_id", name_field="title")
        )

        tips = [
            f"Review {p.document_name} before your next call" for p in playbooks[:3]
        ] or ["Review tier-1 triage and escalation paths before your shift"]

        summary = (
            f"Agent {agent_id} — focus on {focus}. "
            f"Top guides: {', '.join(p.document_name for p in playbooks[:3]) or 'general playbooks'}."
        )

        self._bump_query_count()
        return {
            "agent_id": agent_id,
            "industry": industry,
            "summary": summary,
            "playbooks": [p.model_dump() for p in playbooks],
            "tips": tips,
        }

    async def match_best_practices(self, question: str, industry: str | None = None) -> QueryResponse:
        enriched = f"successful outcome booked positive {industry or ''} {question}"
        request = QueryRequest(question=enriched, top_k=5, industry=industry)
        return await self.search_transcripts(request)

    async def get_topic_insights(self, industry: str | None = None) -> dict:
        seed = f"common customer issues topics {industry or 'all industries'}"
        embedding = await self._embedder.embed(seed)
        raw = self._store.query_corpus(embedding, 20)
        sources = self._parse_results(raw)

        topic_counter: Counter[str] = Counter()
        samples: dict[str, str] = {}
        for src in sources:
            ind = str(src.metadata.get("industry", "general"))
            if industry and ind != industry:
                continue
            topic = ind
            topic_counter[topic] += 1
            if topic not in samples:
                samples[topic] = src.text[:120]

        topics = [
            {"topic": t, "count": c, "sample_text": samples.get(t, "")}
            for t, c in topic_counter.most_common(8)
        ]

        self._bump_query_count()
        return {"industry": industry, "topics": topics}

    async def agent_digest(self, agent_id: str, industry: str | None = None) -> dict:
        question = f"coaching improvement areas for agent {agent_id} in {industry or 'all industries'}"
        embedding = await self._embedder.embed(question)
        playbook_raw = self._store.query_playbooks(embedding, 4)
        playbooks = self._filter_sources(
            self._parse_results(playbook_raw, id_field="playbook_id", name_field="title")
        )

        focus_areas = [p.document_name for p in playbooks[:3]] or ["General call quality", "Empathy", "Closing"]
        summary = (
            f"Weekly coaching digest for {agent_id}: focus on {', '.join(focus_areas)}. "
            "Review similar successful calls and apply playbook guidance."
        )

        self._bump_query_count()
        return {
            "agent_id": agent_id,
            "summary": summary,
            "focus_areas": focus_areas,
            "recommended_playbooks": [p.model_dump() for p in playbooks],
        }

    async def _query_collection(
        self,
        request: QueryRequest,
        collection: str,
        system_prompt: str,
    ) -> QueryResponse:
        start = time.perf_counter()
        top_k = request.top_k or self._settings.top_k

        retrieval_start = time.perf_counter()
        query_text = request.question
        if request.category and request.category in CATEGORY_TAGS:
            query_text += " " + " ".join(CATEGORY_TAGS[request.category])

        embedding = await self._embedder.embed(query_text)

        if collection == "corpus":
            raw = self._store.query_corpus(embedding, top_k)
            id_field, name_field = "call_id", "summary"
        else:
            raw = self._store.query_playbooks(embedding, top_k)
            id_field, name_field = "playbook_id", "title"

        sources = self._filter_sources(self._parse_results(raw, id_field=id_field, name_field=name_field))
        retrieval_ms = (time.perf_counter() - retrieval_start) * 1000

        if request.retrieval_only or not sources:
            answer = self._guide_fallback(sources, request.question)
            generator = "retrieval-only"
        else:
            context = "\n\n".join(
                f"[{s.document_name}] (score {s.score:.3f})\n{s.text}" for s in sources
            )
            user_prompt = f"Question: {request.question}\n\nContext:\n{context}\n\nAnswer with citations:"
            answer, generator = await self._generate(user_prompt, system_prompt)
            if self._is_refusal(answer):
                answer = self._guide_fallback(sources, request.question)
                generator = "guide-fallback"

        self._bump_query_count()

        return QueryResponse(
            question=request.question,
            answer=answer,
            sources=sources,
            retrieval_time_ms=round(retrieval_ms, 2),
            total_time_ms=round((time.perf_counter() - start) * 1000, 2),
            generator=generator,
        )

    async def _generate(self, prompt: str, system: str) -> tuple[str, str]:
        try:
            if await self._ollama.is_available():
                return await self._ollama.generate(prompt, system), "ollama"
        except Exception:
            pass
        if self._groq.is_configured:
            return await self._groq.generate(prompt, system), "groq"
        return self._extractive_fallback(prompt), "extractive"

    @staticmethod
    def _is_refusal(answer: str) -> bool:
        lower = answer.lower().strip()
        if len(lower) < 20:
            return True
        return any(p in lower for p in REFUSAL_PATTERNS)

    @staticmethod
    def _guide_fallback(sources: list[ChunkResult], question: str) -> str:
        if not sources:
            return "No matching guides found. Try rephrasing your question or pick a category below."
        top = sources[0]
        prefix = "Based on your coaching library"
        if any(k in question.lower() for k in SAFETY_KEYWORDS):
            prefix = "⚠️ Safety situation — follow this protocol"
        return f"{prefix} ({top.document_name}):\n\n{top.text[:500]}"

    @staticmethod
    def _extractive_fallback(prompt: str) -> str:
        if "Context:" in prompt:
            ctx = prompt.split("Context:", 1)[1].strip()
            return f"Based on retrieved context: {ctx[:600]}..."
        return "No LLM available. See retrieved source chunks."

    @staticmethod
    def _filter_sources(sources: list[ChunkResult]) -> list[ChunkResult]:
        return [s for s in sources if s.score >= MIN_SOURCE_SCORE]

    @staticmethod
    def _parse_results(
        raw: dict,
        id_field: str = "call_id",
        name_field: str = "summary",
    ) -> list[ChunkResult]:
        if not raw.get("ids") or not raw["ids"][0]:
            return []

        sources: list[ChunkResult] = []
        for i, chunk_id in enumerate(raw["ids"][0]):
            meta = raw["metadatas"][0][i] if raw.get("metadatas") else {}
            text = raw["documents"][0][i] if raw.get("documents") else ""
            distance = raw["distances"][0][i] if raw.get("distances") else 1.0
            score = max(0.0, 1.0 - distance)

            sources.append(
                ChunkResult(
                    chunk_id=chunk_id,
                    document_id=meta.get(id_field, chunk_id),
                    document_name=meta.get(name_field, meta.get("title", "unknown")),
                    text=text,
                    score=round(score, 4),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    metadata=meta,
                )
            )
        return sources

    def _bump_query_count(self) -> None:
        self._total_queries += 1
        self._last_query_at = datetime.now(timezone.utc)

    async def get_status(self) -> dict:
        store_status = self._store.status()
        ollama_up = await self._ollama.is_available()
        return {
            **store_status,
            "ollama_available": ollama_up,
            "groq_configured": self._groq.is_configured,
            "embed_model": self._settings.embed_model,
            "llm_model": self._settings.llm_model,
            "total_queries": self._total_queries,
            "last_query_at": self._last_query_at,
        }
