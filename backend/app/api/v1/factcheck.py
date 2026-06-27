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
from app.services import article_researcher, fact_verifier

router = APIRouter()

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

def get_youtube_video_id(url: str) -> Optional[str]:
    parsed = urlparse(url)
    if parsed.netloc in ["youtube.com", "www.youtube.com"]:
        if "v=" in parsed.query:
            return parsed.query.split("v=")[1].split("&")[0]
        elif "/watch" in parsed.path:
            return parsed.path.split("/")[-1]
    elif parsed.netloc in ["youtu.be", "www.youtu.be"]:
        return parsed.path.lstrip("/")
    return None

async def get_youtube_transcript(video_id: str) -> Optional[str]:
    try:
        async with aiohttp.ClientSession() as session:
            transcript_url = f"https://www.youtube.com/api/timedtext?v={video_id}&lang=en&fmt=json3"
            async with session.get(transcript_url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    if "events" in data:
                        parts = []
                        for event in data["events"]:
                            if "segs" in event:
                                for seg in event["segs"]:
                                    if "utf8" in seg:
                                        parts.append(seg["utf8"])
                        return " ".join(parts)
    except Exception as e:
        print(f"YouTube transcript error: {e}")
    return None

# ============ AGENT 1: Claim Extractor ============
class ClaimExtractor:
    async def extract(self, url: str, max_claims: int = 10) -> tuple[List[Claim], Optional[str], str]:
        """Extract factual claims from URL content (supports YouTube transcripts)"""
        video_title = "Content"
        transcript = None
        
        video_id = get_youtube_video_id(url)
        
        if video_id:
            transcript = await get_youtube_transcript(video_id)
        
        # Try to get text
        text = ""
        if transcript:
            text = transcript
            video_title = f"YouTube Video: {video_id}"
        else:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, timeout=10) as response:
                        html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')

                # Try to get page title
                title_tag = soup.find("title")
                if title_tag:
                    video_title = title_tag.text.strip()

                for script in soup(["script", "style", "nav", "footer"]):
                    script.decompose()

                text = soup.get_text()
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                text = ' '.join(lines)
                # For non-video, we set the transcript to the cleaned text
                transcript = text
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Failed to get content: {str(e)}")
            
            # Extract claims using NLP
            try:
                doc = nlp(text[:10000])  # Limit length

                claims = []
                for sent in doc.sents:
                    if self._is_factual_claim(sent):
                        claims.append(Claim(
                            text=sent.text,
                            context=text[max(0, sent.start_char-100):min(len(text), sent.end_char+100)],
                            confidence=self._calculate_confidence(sent),
                            source=url
                        ))

                        if len(claims) >= max_claims:
                            break

                return claims, transcript, video_title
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
        url_str = str(request.url)
        
        # Step 1: Extract claims, transcript, and title
        extractor = ClaimExtractor()
        claims, transcript, video_title = await extractor.extract(url_str, request.max_claims)
        
        if not claims:
            raise HTTPException(status_code=404, detail="No claims found in the content")
        
        # Step 2: Verify each claim with real news articles
        verified_claims = []
        all_articles = []
        
        for claim in claims:
            # Search for articles specifically for this claim
            articles = article_researcher.search_articles(
                claim.text, 
                max_results=5, 
                reference_text=transcript or ""
            )
            
            all_articles.extend(articles)
            
            # Verify using fact_verifier
            verified_claim = fact_verifier.verify_claim(
                claim.text, 
                request.language, 
                articles
            )
            
            verified_claim['confidence'] = claim.confidence
            verified_claims.append(verified_claim)
        
        # Step 3: Get overall verdict
        overall_result = fact_verifier.aggregate_verdict(verified_claims)
        
        # Step 4: Format to match what frontend expects!
        overall_result['video_title'] = video_title
        overall_result['has_transcript'] = transcript is not None
        overall_result['transcript'] = transcript[:5000] if transcript else None
        overall_result['claims'] = verified_claims
        overall_result['research_articles'] = all_articles[:15]
        overall_result['sources'] = all_articles[:15]
        
        return overall_result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fact-checking failed: {str(e)}")

# ============ STREAMING ENDPOINT (Real-time) ============
@router.post("/stream")
async def verify_url_stream(request: FactCheckRequest):
    """Stream fact-checking progress in real-time"""
    url_str = str(request.url)
    async def generate_stream():
        try:
            # Yield initial status
            yield f"data: {json.dumps({'type': 'progress', 'step': 'starting', 'message': 'Starting fact check...', 'percentage': 10, 'status': 'in_progress'})}\n\n"
            await asyncio.sleep(0.3)
            
            # Step 1: Extract claims
            yield f"data: {json.dumps({'type': 'progress', 'step': 'extracting', 'message': 'Extracting content from URL...', 'percentage': 25, 'status': 'in_progress'})}\n\n"
            extractor = ClaimExtractor()
            claims, transcript, video_title = await extractor.extract(url_str, request.max_claims)
            
            if not claims:
                yield f"data: {json.dumps({'type': 'error', 'message': 'No claims found'})}\n\n"
                return
            
            yield f"data: {json.dumps({'type': 'progress', 'step': 'extracting', 'message': f'Found {len(claims)} claims to verify!', 'percentage': 35, 'status': 'in_progress'})}\n\n"
            await asyncio.sleep(0.2)
            
            # Step 2: Extract claims
            yield f"data: {json.dumps({'type': 'progress', 'step': 'claims', 'message': 'Analyzing content...', 'percentage': 45, 'status': 'in_progress'})}\n\n"
            await asyncio.sleep(0.3)
            
            # Step 3: Process each claim
            verified_claims = []
            all_articles = []
            
            for i, claim in enumerate(claims):
                progress = int(45 + ((i + 0.5) / len(claims)) * 45)
                
                yield f"data: {json.dumps({'type': 'progress', 'step': 'researching', 'message': f'Researching claim {i+1}/{len(claims)}...', 'percentage': progress, 'status': 'in_progress'})}\n\n"
                
                articles = article_researcher.search_articles(
                    claim.text, 
                    max_results=5, 
                    reference_text=transcript or ""
                )
                all_articles.extend(articles)
                
                yield f"data: {json.dumps({'type': 'progress', 'step': 'verifying', 'message': f'Verifying claim {i+1}/{len(claims)}...', 'percentage': progress + 3, 'status': 'in_progress'})}\n\n"
                
                verified_claim = fact_verifier.verify_claim(
                    claim.text, 
                    request.language, 
                    articles
                )
                verified_claim['confidence'] = claim.confidence
                verified_claims.append(verified_claim)
            
            # Step 4: Generate final verdict
            yield f"data: {json.dumps({'type': 'progress', 'step': 'synthesizing', 'message': 'Generating final report...', 'percentage': 95, 'status': 'in_progress'})}\n\n"
            await asyncio.sleep(0.5)
            
            overall_result = fact_verifier.aggregate_verdict(verified_claims)
            
            # Format to what frontend expects!
            overall_result['video_title'] = video_title
            overall_result['has_transcript'] = transcript is not None
            overall_result['transcript'] = transcript[:5000] if transcript else None
            overall_result['claims'] = verified_claims
            overall_result['research_articles'] = all_articles[:15]
            overall_result['sources'] = all_articles[:15]
            
            yield f"data: {json.dumps({'type': 'progress', 'step': 'complete', 'message': 'Fact check complete!', 'percentage': 100, 'status': 'completed'})}\n\n"
            await asyncio.sleep(0.1)
            
            yield f"data: {json.dumps({'type': 'complete', 'result': overall_result})}\n\n"
            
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