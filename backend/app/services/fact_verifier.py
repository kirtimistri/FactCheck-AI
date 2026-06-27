import logging
import os
from typing import List, Dict, Any

from .article_researcher import article_researcher, SUPPORTING_TERMS, CONTRADICTING_TERMS

logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

KNOWN_FALSE = (
    "earth is flat", "moon landing hoax", "vaccines cause autism",
    "climate change hoax", "5g causes coronavirus", "covid is a hoax",
    # Hindi common misconceptions
    "पृथ्वी सपाट है", "चंद्रमा aterrizा झूठा था", "टीके ऑटिज्म पैदा करते हैं",
    "जलवायु परिवर्तन एक धोखा है", "5G से कोरोनावायरस फैलता है", "कोविड एक धोखा है",
)
KNOWN_TRUE = (
    "water is h2o", "earth orbits sun", "humans need oxygen",
    "vaccines save lives", "smoking causes cancer",
    # Hindi facts
    "पानी H2O है", "पृथ्वी सूर्य का चक्कर लगाती है", "मनुष्यों को ऑक्सीजन की आवश्यकता होती है",
    "टीके जानें बचाते हैं", "धूम्रपान से कैंसर होता है",
)


class FactVerifier:
    def verify_claim(
        self,
        claim_text: str,
        language: str = "en",
        articles: List[Dict[str, Any]] = None,
    ) -> dict:
        """Verify a claim using research articles and evidence analysis."""
        logger.info("Verifying claim: '%s...'", claim_text[:60])

        if articles is None:
            articles = article_researcher.search_articles(claim_text, max_results=5)

        claim_lower = claim_text.lower()

        for term in KNOWN_FALSE:
            if term in claim_lower:
                return self._build_result(
                    claim_text, "False",
                    "This claim has been widely debunked by scientific consensus and fact-checking organizations.",
                    0.92, articles,
                )

        for term in KNOWN_TRUE:
            if term in claim_lower:
                return self._build_result(
                    claim_text, "True",
                    "This claim is supported by established scientific evidence.",
                    0.90, articles,
                )

        if OPENAI_API_KEY and articles:
            llm_result = self._verify_with_openai(claim_text, articles)
            if llm_result:
                return llm_result

        return self._verify_from_articles(claim_text, articles)

    def _verify_from_articles(
        self, claim_text: str, articles: List[Dict[str, Any]]
    ) -> dict:
        if not articles:
            return self._build_result(
                claim_text, "Unproven",
                "No research articles were found to verify this claim. More investigation is needed.",
                0.35, [],
            )

        support_score = 0.0
        contradict_score = 0.0

        for article in articles:
            # Weight evidence by relevance to source material
            relevance = article.get("relevance_score", 0.5)  # Default to 0.5 if no relevance score
            combined = f"{article.get('title', '')} {article.get('snippet', '')} {article.get('conclusion', '')}".lower()
            support_score += sum(1 for t in SUPPORTING_TERMS if t in combined) * relevance
            contradict_score += sum(1 for t in CONTRADICTING_TERMS if t in combined) * relevance

            stance = article.get("conclusion", "")
            if "false" in stance.lower() or "misleading" in stance.lower():
                contradict_score += 2 * relevance
            elif "support" in stance.lower():
                support_score += 2 * relevance

        total = support_score + contradict_score
        if total == 0:
            verdict = "Unproven"
            explanation = (
                f"Found {len(articles)} related articles but none provide a clear verdict. "
                "The claim requires further expert review."
            )
            confidence = 0.45
        elif contradict_score > support_score * 1.5:
            verdict = "False"
            explanation = (
                f"Research across {len(articles)} articles suggests this claim is likely false. "
                f"{contradict_score} pieces of contradicting evidence were found vs "
                f"{support_score} supporting."
            )
            confidence = min(0.90, 0.55 + contradict_score * 0.05)
        elif support_score > contradict_score * 1.5:
            verdict = "True"
            explanation = (
                f"Research across {len(articles)} articles supports this claim. "
                f"{support_score} supporting sources found vs {contradict_score} contradicting."
            )
            confidence = min(0.88, 0.55 + support_score * 0.05)
        elif contradict_score > 0 and support_score > 0:
            verdict = "Partially True"
            explanation = (
                f"Mixed evidence found in {len(articles)} articles — "
                "the claim contains elements of truth but may lack context or be misleading."
            )
            confidence = 0.60
        else:
            verdict = "Unproven"
            explanation = "Insufficient clear evidence to confirm or refute this claim."
            confidence = 0.50

        return self._build_result(claim_text, verdict, explanation, confidence, articles)

    def _verify_with_openai(
        self, claim_text: str, articles: List[Dict[str, Any]]
    ) -> dict | None:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=OPENAI_API_KEY)
            evidence_text = "\n\n".join(
                f"Source: {a.get('title')}\nSnippet: {a.get('snippet')}\nURL: {a.get('url')}"
                for a in articles[:5]
            )

            response = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a fact-checker. Analyze the claim against the research articles. "
                            "Respond in JSON with keys: verdict (True/False/Partially True/Misleading/Unproven), "
                            "explanation (2-3 sentences citing sources), confidence (0.0-1.0)."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Claim: {claim_text}\n\nResearch articles:\n{evidence_text}",
                    },
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
            )

            import json
            result = json.loads(response.choices[0].message.content)
            return self._build_result(
                claim_text,
                result.get("verdict", "Unproven"),
                result.get("explanation", "Analysis complete."),
                float(result.get("confidence", 0.6)),
                articles,
            )
        except Exception as e:
            logger.warning("OpenAI verification failed, using article heuristics: %s", e)
            return None

    def _build_result(
        self,
        claim_text: str,
        verdict: str,
        explanation: str,
        confidence: float,
        articles: List[Dict[str, Any]],
    ) -> dict:
        formatted_articles = []
        total_relevance = 0.0
        count_with_relevance = 0

        for a in articles:
            formatted_articles.append({
                "title": a.get("title", "Untitled"),
                "url": a.get("url", ""),
                "snippet": a.get("snippet", ""),
                "source": a.get("source", "Web"),
                "conclusion": a.get("conclusion", ""),
            })

            # Collect relevance data if available
            if "relevance_score" in a:
                total_relevance += a["relevance_score"]
                count_with_relevance += 1

        result = {
            "verdict": verdict,
            "explanation": explanation,
            "confidence": round(confidence, 2),
            "research_articles": formatted_articles,
            "sources_checked": formatted_articles,
        }

        # Add average relevance if we have relevance data
        if count_with_relevance > 0:
            avg_relevance = total_relevance / count_with_relevance
            result["source_relevance"] = round(avg_relevance, 2)

        return result

    def verify_claims(self, claims: list, language: str = "en") -> list:
        results = []
        for claim in claims:
            claim_text = claim.get("text", "") if isinstance(claim, dict) else str(claim)
            result = self.verify_claim(claim_text, language)
            if isinstance(claim, dict):
                claim.update(result)
                results.append(claim)
            else:
                results.append({"text": claim_text, **result})
        return results

    def aggregate_verdict(self, verified_claims: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Build overall verdict and conclusion from all verified claims."""
        if not verified_claims:
            return {
                "verdict": "Unproven",
                "explanation": "No claims could be extracted from the transcript.",
                "confidence": 0.3,
                "conclusion": "Unable to fact-check — no factual claims were identified in the video.",
                "research_articles": [],
            }

        verdict_priority = {
            "False": 5, "Misleading": 4, "Partially True": 3,
            "Unproven": 2, "True": 1,
        }

        worst = max(
            verified_claims,
            key=lambda c: verdict_priority.get(c.get("verdict", "Unproven"), 0),
        )

        all_articles = []
        seen_urls = set()
        for claim in verified_claims:
            for article in claim.get("research_articles", []):
                url = article.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    all_articles.append(article)

        true_count = sum(1 for c in verified_claims if c.get("verdict") == "True")
        false_count = sum(1 for c in verified_claims if c.get("verdict") in ("False", "Misleading"))
        total = len(verified_claims)
        avg_confidence = sum(c.get("confidence", 0.5) for c in verified_claims) / total

        # Calculate average relevance score of research articles
        avg_relevance = 0.0
        if all_articles:
            relevance_scores = [article.get("relevance_score", 0.0) for article in all_articles]
            avg_relevance = sum(relevance_scores) / len(relevance_scores)

        overall_verdict = worst.get("verdict", "Unproven")
        if false_count > total / 2:
            overall_verdict = "False"
        elif true_count > total / 2:
            overall_verdict = "True"
        elif true_count > 0 and false_count > 0:
            overall_verdict = "Partially True"

        confidence_pct = round(avg_confidence * 100)
        relevance_pct = round(avg_relevance * 100)

        conclusion = (
            f"Analyzed {total} claim(s) from the video transcript and reviewed "
            f"{len(all_articles)} research article(s). "
            f"{true_count} claim(s) appear supported, {false_count} appear false or misleading. "
            f"Overall verdict: {overall_verdict}. "
            f"Source relevance: {relevance_pct}%."
        )

        return {
            "verdict": overall_verdict,
            "explanation": worst.get("explanation", ""),
            "confidence": round(avg_confidence, 2),
            "source_relevance": round(avg_relevance, 2),
            "conclusion": conclusion,
            "research_articles": all_articles,
        }


fact_verifier = FactVerifier()
