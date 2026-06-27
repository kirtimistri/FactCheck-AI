import json
import re
from typing import List, Dict

class ClaimExtractor:
    def __init__(self):
        # Use simple pattern matching + AI if available
        self.factual_indicators = {
            'en': ['is', 'are', 'was', 'were', 'has', 'have', 'will', 'would', 'could', 'should',
                   'according to', 'research shows', 'study found', 'reported that'],
            'hi': ['है', 'हैं', 'था', 'थी', 'थे', 'के अनुसार', 'अध्ययन', 'रिसर्च', 'सर्वेक्षण', 
                   'रिपोर्ट', 'बताया', 'कहा']
        }
    
    def extract_claims(self, text: str, language: str = 'en') -> List[Dict]:
        """Extract factual claims from text"""
        
        # Split into sentences
        sentences = self._split_sentences(text, language)
        
        claims = []
        indicators = self.factual_indicators.get(language, self.factual_indicators['en'])
        
        for sentence in sentences:
            if self._is_factual(sentence, indicators):
                claims.append({
                    'claim': sentence.strip(),
                    'context': sentence.strip()[:100] + '...' if len(sentence) > 100 else sentence.strip(),
                    'language': language
                })
        
        # If no claims found, try AI-based extraction
        if len(claims) == 0:
            claims = self._extract_with_ai(text, language)
        
        return claims
    
    def _split_sentences(self, text: str, language: str) -> List[str]:
        """Split text into sentences"""
        if language == 'hi':
            # Hindi sentence boundaries
            sentences = re.split(r'[।.!?]', text)
        else:
            # English sentence boundaries
            sentences = re.split(r'[.!?]', text)
        
        return [s.strip() for s in sentences if len(s.strip()) > 20]
    
    def _is_factual(self, sentence: str, indicators: List[str]) -> bool:
        """Check if sentence contains factual indicators"""
        sentence_lower = sentence.lower()
        return any(indicator in sentence_lower for indicator in indicators)
    
    def _extract_with_ai(self, text: str, language: str) -> List[Dict]:
        """Extract claims using AI (if API key is available)"""
        try:
            import httpx
            
            # Try using a free model via Hugging Face
            # This is a fallback - you can implement OpenAI/Gemini here
            
            # Simple pattern-based extraction for fallback
            claims = []
            
            # Look for statements that appear factual
            patterns = [
                r'([A-Z][^.?!]*[0-9]+[%])',  # Contains percentages
                r'([A-Z][^.?!]*(million|billion|thousand)[^.?!]*?)',  # Contains numbers
                r'([A-Z][^.?!]*(according to|reported|study)[^.?!]*?)',  # Has attribution
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                for match in matches:
                    if len(str(match)) > 20:
                        claims.append({
                            'claim': str(match).strip(),
                            'context': str(match)[:100] + '...',
                            'language': language
                        })
            
            return claims[:10]  # Limit to 10 claims
            
        except Exception as e:
            # Return empty if AI extraction fails
            return []