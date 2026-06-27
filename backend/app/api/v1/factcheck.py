# app/routes/fact_check.py
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, HttpUrl
from typing import List, Optional, Dict, Any
import asyncio
import json
from datetime import datetime
import aiohttp
from bs4 import BeautifulSoup
import spacy
from googlesearch import search
import requests
from urllib.parse import urlparse

router = APIRouter(tags=["fact-check"])

# Models
class FactCheckRequest(BaseModel):
    url: HttpUrl
    language: str = "en"
    max_claims: int = 10
    deep_analysis: bool = False

class Claim(BaseModel):
    text: str
    context: str
    confidence: float
    source: str

class Source(BaseModel):
    url: str
    title: str
    snippet: str
    relevance_score: float
    date: Optional[str] = None

class VerificationResult(BaseModel):
    claim: str
    verdict: str  # TRUE, FALSE, MISLEADING, UNVERIFIED
    confidence: float
    sources: List[Source]
    explanation: str
    timestamp: datetime

# Initialize NLP (load once)
try:
    nlp = spacy.load("en_core_web_sm")
except:
    import subprocess
    subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"])
    nlp = spacy.load("en_core_web_sm")

# ============ AGENT 1: Claim Extractor ============
class ClaimExtractor:
    async def extract(self, url: str, max_claims: int = 10) -> List[Claim]:
        """Extract factual claims from URL content"""
        try:
            # Fetch content
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    html = await response.text()
            
            # Parse HTML
            soup = BeautifulSoup(html, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            text = ' '.join(lines)
            
            # Extract claims using NLP
            doc = nlp(text[:10000])  # Limit length
            
            claims = []
            for sent in doc.sents:
                # Look for factual statements (heuristics)
                if self._is_factual_claim(sent):
                    claims.append(Claim(
                        text=sent.text,
                        context=text[max(0, sent.start-100):min(len(text), sent.end+100)],
                        confidence=self._calculate_confidence(sent),
                        source=url
                    ))
                    
                    if len(claims) >= max_claims:
                        break
            
            return claims
            
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to extract claims: {str(e)}")
    
    def _is_factual_claim(self, sent) -> bool:
        """Heuristic to detect factual claims"""
        # Look for numbers, percentages, dates
        has_numbers = any(token.is_digit for token in sent)
        has_entities = any(ent.label_ in ["DATE", "PERCENT", "MONEY", "ORDINAL"] for ent in sent.ents)
        return has_numbers or has_entities
    
    def _calculate_confidence(self, sent) -> float:
        """Calculate claim confidence based on structure"""
        confidence = 0.5
        if any(ent.label_ in ["DATE"] for ent in sent.ents):
            confidence += 0.2
        if any(ent.label_ in ["PERCENT", "MONEY"] for ent in sent.ents):
            confidence += 0.3
        return min(confidence, 1.0)

# ============ AGENT 2: Source Retriever ============
class SourceRetriever:
    async def search(self, claim: str, max_sources: int = 5) -> List[Source]:
        """Search for sources to verify claim"""
        sources = []
        
        try:
            # Use multiple search strategies
            search_queries = [
                f'"{claim.text}" fact check',
                claim.text[:50] + " research study",
                claim.text[:50] + " evidence"
            ]
            
            for query in search_queries[:2]:  # Limit to avoid rate limits
                try:
                    # Fallback to requests + BeautifulSoup if googlesearch fails
                    results = self._search_with_fallback(query)
                    sources.extend(results)
                except Exception as e:
                    print(f"Search failed for query '{query}': {e}")
                    continue
            
            # Deduplicate and sort by relevance
            unique_sources = self._deduplicate_sources(sources)
            return unique_sources[:max_sources]
            
        except Exception as e:
            print(f"Source retrieval error: {e}")
            return []
    
    def _search_with_fallback(self, query: str) -> List[Source]:
        """Fallback search using different methods"""
        sources = []
        
        # Method 1: Try Google Custom Search or similar
        try:
            # Use requests to search (simplified)
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(search_url, headers=headers, timeout=5)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                # Parse search results (simplified)
                for result in soup.select('.g')[:3]:
                    title_elem = result.select_one('h3')
                    link_elem = result.select_one('a')
                    snippet_elem = result.select_one('.VwiC3b')
                    
                    if title_elem and link_elem:
                        sources.append(Source(
                            url=link_elem.get('href', ''),
                            title=title_elem.text,
                            snippet=snippet_elem.text if snippet_elem else "",
                            relevance_score=0.7,
                            date=None
                        ))
        except:
            pass
        
        # Method 2: Wikipedia search
        try:
            wiki_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={query.replace(' ', '%20')}&format=json"
            response = requests.get(wiki_url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                for result in data.get('query', {}).get('search', [])[:2]:
                    sources.append(Source(
                        url=f"https://en.wikipedia.org/wiki/{result['title'].replace(' ', '_')}",
                        title=result['title'],
                        snippet=result.get('snippet', '').replace('<span class="searchmatch">', '').replace('</span>', ''),
                        relevance_score=0.6,
                        date=None
                    ))
        except:
            pass
        
        return sources
    
    def _deduplicate_sources(self, sources: List[Source]) -> List[Source]:
        """Remove duplicate sources"""
        seen = set()
        unique = []
        for source in sources:
            if source.url not in seen:
                seen.add(source.url)
                unique.append(source)
        return unique

# ============ AGENT 3: Claim Analyzer ============
class ClaimAnalyzer:
    async def analyze(self, claim: Claim, sources: List[Source]) -> VerificationResult:
        """Analyze claim against sources"""
        if not sources:
            return VerificationResult(
                claim=claim.text,
                verdict="UNVERIFIED",
                confidence=0.0,
                sources=[],
                explanation="No sources found to verify this claim",
                timestamp=datetime.now()
            )
        
        # Analyze each source
        supporting = 0
        contradicting = 0
        explanations = []
        
        for source in sources:
            # Simple keyword matching (enhance with semantic similarity)
            claim_words = set(claim.text.lower().split())
            snippet_words = set(source.snippet.lower().split())
            
            overlap = len(claim_words & snippet_words) / len(claim_words) if claim_words else 0
            
            if overlap > 0.3:
                supporting += 1
                explanations.append(f"Source supports claim: {source.title}")
            elif overlap < 0.1:
                contradicting += 1
                explanations.append(f"Source contradicts claim: {source.title}")
        
        # Determine verdict
        if supporting > contradicting:
            verdict = "TRUE" if supporting >= 2 else "LIKELY TRUE"
            confidence = min(0.9, 0.5 + (supporting * 0.1))
        elif contradicting > supporting:
            verdict = "FALSE" if contradicting >= 2 else "LIKELY FALSE"
            confidence = min(0.9, 0.5 + (contradicting * 0.1))
        else:
            verdict = "MISLEADING"
            confidence = 0.4
        
        return VerificationResult(
            claim=claim.text,
            verdict=verdict,
            confidence=confidence,
            sources=sources[:3],
            explanation="; ".join(explanations) if explanations else "Analysis complete",
            timestamp=datetime.now()
        )

# ============ AGENT 4: Report Generator ============
class ReportGenerator:
    async def generate(self, results: List[VerificationResult]) -> Dict[str, Any]:
        """Generate comprehensive report"""
        return {
            "summary": {
                "total_claims": len(results),
                "true_claims": sum(1 for r in results if r.verdict in ["TRUE", "LIKELY TRUE"]),
                "false_claims": sum(1 for r in results if r.verdict in ["FALSE", "LIKELY FALSE"]),
                "unverified": sum(1 for r in results if r.verdict == "UNVERIFIED"),
                "misleading": sum(1 for r in results if r.verdict == "MISLEADING")
            },
            "results": [r.dict() for r in results],
            "generated_at": datetime.now().isoformat(),
            "overall_credibility": self._calculate_credibility(results)
        }
    
    def _calculate_credibility(self, results: List[VerificationResult]) -> float:
        """Calculate overall credibility score"""
        if not results:
            return 0.0
        
        scores = {
            "TRUE": 1.0,
            "LIKELY TRUE": 0.8,
            "MISLEADING": 0.5,
            "LIKELY FALSE": 0.2,
            "FALSE": 0.0,
            "UNVERIFIED": 0.3
        }
        
        avg_score = sum(scores.get(r.verdict, 0.5) for r in results) / len(results)
        return round(avg_score, 2)

# ============ MAIN ENDPOINT ============
@router.post("/")
async def verify_url(request: FactCheckRequest):
    """Main fact-checking endpoint"""
    try:
        # Initialize agents
        extractor = ClaimExtractor()
        retriever = SourceRetriever()
        analyzer = ClaimAnalyzer()
        reporter = ReportGenerator()
        
        # Step 1: Extract claims
        claims = await extractor.extract(str(request.url), request.max_claims)
        if not claims:
            raise HTTPException(status_code=404, detail="No claims found in the content")
        
        # Step 2: Verify each claim
        results = []
        for claim in claims:
            # Find sources
            sources = await retriever.search(claim)
            
            # Analyze
            result = await analyzer.analyze(claim, sources)
            results.append(result)
        
        # Step 3: Generate report
        report = await reporter.generate(results)
        
        return {
            "status": "success",
            "url": str(request.url),
            "report": report
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fact-checking failed: {str(e)}")

# ============ STREAMING ENDPOINT (Real-time) ============
@router.post("/stream")
async def verify_url_stream(request: FactCheckRequest):
    """Stream fact-checking progress in real-time"""
    async def generate_stream():
        try:
            # Yield initial status
            yield f"data: {json.dumps({'type': 'progress', 'step': 'started', 'message': 'Starting fact-check...', 'status': 'started'})}\n\n"
            await asyncio.sleep(0.1)
            
            # Step 1: Extract claims
            yield f"data: {json.dumps({'type': 'progress', 'step': 'extracting', 'message': 'Extracting claims from content...', 'status': 'progressing'})}\n\n"
            extractor = ClaimExtractor()
            claims = await extractor.extract(str(request.url), request.max_claims)
            
            if not claims:
                yield f"data: {json.dumps({'type': 'error', 'message': 'No claims found'})}\n\n"
                return
            
            yield f"data: {json.dumps({'type': 'progress', 'step': 'extracted', 'message': f'Extracted {len(claims)} claims', 'status': 'progressing'})}\n\n"
            
            # Step 2: Process each claim
            retriever = SourceRetriever()
            analyzer = ClaimAnalyzer()
            results = []
            
            for i, claim in enumerate(claims):
                progress = int((i + 1) / len(claims) * 100)
                
                yield f"data: {json.dumps({
                    'type': 'progress',
                    'step': 'searching',
                    'claim': claim.text,
                    'percentage': progress,
                    'message': f'Searching sources for claim {i+1}/{len(claims)}...',
                    'status': 'progressing'
                })}\n\n"
                
                sources = await retriever.search(claim)
                
                yield f"data: {json.dumps({
                    'type': 'progress',
                    'step': 'analyzing',
                    'claim': claim.text,
                    'sources_found': len(sources),
                    'percentage': progress,
                    'status': 'progressing'
                })}\n\n"
                
                result = await analyzer.analyze(claim, sources)
                results.append(result)
                
                yield f"data: {json.dumps({
                    'type': 'progress',
                    'step': 'verified',
                    'claim': claim.text,
                    'verdict': result.verdict,
                    'confidence': result.confidence,
                    'percentage': progress,
                    'status': 'progressing'
                })}\n\n"
            
            # Step 3: Generate report
            reporter = ReportGenerator()
            report = await reporter.generate(results)
            
            yield f"data: {json.dumps({
                'type': 'complete',
                'result': report,
                'message': 'Fact-checking complete!'
            })}\n\n"
            
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )

# ============ HEALTH CHECK ============
@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "fact-check",
        "timestamp": datetime.now().isoformat()
    }