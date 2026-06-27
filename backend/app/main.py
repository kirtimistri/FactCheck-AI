# app/main.py - Updated Fact-Check Endpoint

import aiohttp
from bs4 import BeautifulSoup
import re
from datetime import datetime
from typing import List, Dict, Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
import json

# ... (previous code remains the same)

class SourceSearcher:
    async def search(self, claim: str) -> List[Dict[str, Any]]:
        """Search for sources including news articles and Google results"""
        sources = []
        
        # Extract keywords
        keywords = re.findall(r'\b\w+\b', claim.lower())
        keywords = [k for k in keywords if len(k) > 3][:5]
        query = " ".join(keywords)
        
        # 1. Search News Articles
        news_sources = await self.search_news(query)
        sources.extend(news_sources)
        
        # 2. Search Google Results
        google_sources = await self.search_google(query)
        sources.extend(google_sources)
        
        # 3. Search Wikipedia (as additional source)
        wiki_sources = await self.search_wikipedia(query)
        sources.extend(wiki_sources)
        
        return sources[:10]  # Limit to 10 sources
    
    async def search_news(self, query: str) -> List[Dict[str, Any]]:
        """Search for news articles related to the claim"""
        news_sources = []
        
        try:
            # Use News API or Google News
            news_url = f"https://news.google.com/rss/search?q={query.replace(' ', '+')}&hl=en-US&gl=US&ceid=US:en"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(news_url, timeout=5) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'xml')
                        
                        for item in soup.find_all('item')[:5]:
                            title = item.find('title')
                            link = item.find('link')
                            description = item.find('description')
                            pub_date = item.find('pubDate')
                            
                            if title and link:
                                news_sources.append({
                                    'title': title.text,
                                    'url': link.text,
                                    'snippet': description.text[:200] if description else '',
                                    'date': pub_date.text if pub_date else None,
                                    'type': 'news',
                                    'source': 'Google News'
                                })
        except Exception as e:
            print(f"News search error: {e}")
        
        return news_sources
    
    async def search_google(self, query: str) -> List[Dict[str, Any]]:
        """Search Google for related content"""
        google_sources = []
        
        try:
            # Google search (simplified)
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}&num=5"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(search_url, headers=headers, timeout=5) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Extract search results
                        for result in soup.select('.g')[:5]:
                            title_elem = result.select_one('h3')
                            link_elem = result.select_one('a')
                            snippet_elem = result.select_one('.VwiC3b')
                            
                            if title_elem and link_elem:
                                link = link_elem.get('href', '')
                                # Clean the link
                                if link.startswith('/url?q='):
                                    link = link.split('/url?q=')[1].split('&')[0]
                                
                                google_sources.append({
                                    'title': title_elem.text,
                                    'url': link,
                                    'snippet': snippet_elem.text if snippet_elem else '',
                                    'type': 'google',
                                    'source': 'Google Search'
                                })
        except Exception as e:
            print(f"Google search error: {e}")
        
        return google_sources
    
    async def search_wikipedia(self, query: str) -> List[Dict[str, Any]]:
        """Search Wikipedia for related articles"""
        wiki_sources = []
        
        try:
            wiki_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={query.replace(' ', '%20')}&format=json"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(wiki_url, timeout=5) as response:
                    if response.status == 200:
                        data = await response.json()
                        for result in data.get('query', {}).get('search', [])[:3]:
                            title = result.get('title', '')
                            if title:
                                wiki_sources.append({
                                    'title': title,
                                    'url': f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}",
                                    'snippet': result.get('snippet', '').replace('<span class="searchmatch">', '').replace('</span>', ''),
                                    'type': 'wikipedia',
                                    'source': 'Wikipedia'
                                })
        except Exception as e:
            print(f"Wikipedia search error: {e}")
        
        return wiki_sources

class ClaimAnalyzer:
    async def analyze(self, claim: str, sources: List[Dict[str, Any]]) -> ClaimResult:
        """Analyze claim against sources with improved verification"""
        if not sources:
            return ClaimResult(
                claim=claim,
                verdict="UNVERIFIED",
                confidence=0.0,
                explanation="No sources found to verify this claim",
                sources=[]
            )
        
        supporting = 0
        contradicting = 0
        evidence_sources = []
        
        for source in sources[:5]:
            try:
                # Check source content
                async with aiohttp.ClientSession() as session:
                    async with session.get(source['url'], timeout=5) as response:
                        if response.status == 200:
                            html = await response.text()
                            soup = BeautifulSoup(html, 'html.parser')
                            text = soup.get_text().lower()
                            
                            # Analyze if source supports or contradicts
                            claim_lower = claim.lower()
                            claim_words = set(re.findall(r'\b\w+\b', claim_lower))
                            
                            if len(claim_words) > 3:
                                matches = sum(1 for word in claim_words if word in text)
                                match_ratio = matches / len(claim_words)
                                
                                # Check for contradictory terms
                                contradiction_terms = ['false', 'incorrect', 'wrong', 'misleading', 'debunked']
                                has_contradiction = any(term in text for term in contradiction_terms)
                                
                                if has_contradiction and match_ratio > 0.3:
                                    contradicting += 1
                                    evidence_sources.append({
                                        **source,
                                        'verdict': 'contradicts'
                                    })
                                elif match_ratio > 0.4:
                                    supporting += 1
                                    evidence_sources.append({
                                        **source,
                                        'verdict': 'supports'
                                    })
            except:
                continue
        
        # Determine verdict
        if supporting > contradicting and supporting >= 2:
            verdict = "VERIFIED"
            confidence = min(0.95, 0.6 + (supporting * 0.1))
            explanation = f"Found {supporting} sources supporting this claim"
        elif contradicting > supporting and contradicting >= 2:
            verdict = "FALSE"
            confidence = min(0.95, 0.6 + (contradicting * 0.1))
            explanation = f"Found {contradicting} sources contradicting this claim"
        elif supporting > 0 and contradicting > 0:
            verdict = "MISLEADING"
            confidence = 0.5
            explanation = "Found both supporting and contradicting evidence"
        elif supporting > 0:
            verdict = "LIKELY TRUE"
            confidence = 0.7
            explanation = f"Found {supporting} sources supporting this claim"
        elif contradicting > 0:
            verdict = "LIKELY FALSE"
            confidence = 0.7
            explanation = f"Found {contradicting} sources contradicting this claim"
        else:
            verdict = "INCONCLUSIVE"
            confidence = 0.3
            explanation = "Insufficient evidence to determine"

        return ClaimResult(
            claim=claim,
            verdict=verdict,
            confidence=confidence,
            explanation=explanation,
            sources=evidence_sources[:5]  # Return up to 5 sources with evidence
        )