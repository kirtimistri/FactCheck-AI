import logging
import re
import random
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class ClaimExtractor:
    def __init__(self):
        # In a real implementation, you would load NLP models here
        # For demo, we'll use pattern matching and simple heuristics
        pass

    def extract_claims(self, text: str, language: str = "en") -> list:
        """
        Extract factual claims from text.
        Returns list of claim objects with text and metadata.
        For demo, we'll use pattern matching to find potential claims.
        """
        print(f"Extracting claims from text (language: {language})")

        claims = []

        # Split text into sentences
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]

        # Patterns that often indicate factual claims
        claim_patterns = [
            r'\d+%',  # Percentages
            r'according to',  # Attribution
            r'study shows?',  # Research findings
            r'research indicates?',  # Research findings
            r'experts? say',  # Expert opinions
            r'data suggests?',  # Data-driven claims
            r'report states?',  # Report findings
            r'scientists? found',  # Scientific discoveries
            r'it is known that',  # Established facts
            r'studies have shown',  # Research consensus
            r'in \d{4}',  # Year-specific claims
            r'was (?:found|discovered|shown)',  # Passive discoveries
        ]

        # Language-specific patterns
        if language.startswith("hi"):  # Hindi
            claim_patterns.extend([
                r'अनुसंधान से पता चलता है',
                r'वैज्ञानिकों ने पाया',
                r'रिपोर्ट में कहा गया है',
                r'\d+%',  # Percentages work across languages
            ])
        elif language.startswith("es"):  # Spanish
            claim_patterns.extend([
                r'según',  # according to
                r'estudio muestra',  # study shows
                r'investigación indica',  # research indicates
                r'los expertos dicen',  # experts say
                r'los datos sugieren',  # data suggests
            ])
        elif language.startswith("fr"):  # French
            claim_patterns.extend([
                r'selon',  # according to
                r'une étude montre',  # study shows
                'les recherches indiquent',  # research indicates
                'les experts disent',  # experts say
                'les données suggèrent',  # data suggests
            ])

        # Process each sentence
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 10:  # Skip very short sentences
                continue

            # Check if sentence matches any claim patterns
            is_claim = False
            confidence = 0.3  # Base confidence

            for pattern in claim_patterns:
                if re.search(pattern, sentence.lower()):
                    is_claim = True
                    confidence = min(0.9, 0.5 + len(re.findall(pattern, sentence.lower())) * 0.1)
                    break

            # Additional heuristics for claim likelihood
            # Check for definitive statements
            if any(word in sentence.lower() for word in ['is', 'are', 'was', 'were', 'will be', 'has been']):
                confidence += 0.1

            # Check for causal language
            if any(word in sentence.lower() for word in ['causes', 'leads to', 'results in', 'due to']):
                confidence += 0.15

            # Check for comparative language
            if any(word in sentence.lower() for word in ['more than', 'less than', 'compared to', 'versus']):
                confidence += 0.1

            # If it looks like a claim, add it
            if is_claim and confidence > 0.4:
                # Clean up the sentence
                clean_sentence = re.sub(r'\s+', ' ', sentence).strip()

                # Avoid duplicates
                if not any(c["text"].lower() == clean_sentence.lower() for c in claims):
                    claims.append({
                        "text": clean_sentence,
                        "confidence": min(0.95, confidence),
                        "word_count": len(clean_sentence.split()),
                        "char_count": len(clean_sentence),
                        "source_sentence": sentence
                    })

        # If we didn't find enough claims, extract some noun phrases as potential claims
        if len(claims) < 2 and len(sentences) > 0:
            # Simple noun phrase extraction (very basic)
            for sentence in sentences[:3]:  # Check first 3 sentences
                words = sentence.split()
                # Look for sequences of nouns/proper nouns
                noun_sequences = []
                current_seq = []

                # Very simplified POS-like tagging (just checking capitalization and common noun endings)
                for word in words:
                    clean_word = re.sub(r'[^\w]', '', word)
                    if (len(clean_word) > 2 and
                        (clean_word[0].isupper() or  # Capitalized
                         clean_word.endswith(('tion', 'sion', 'ness', 'ment', 'ance', 'ence', 'ity', 'ty', 'ic', 'al', 'ous', 'ive', 'ish', 'ful', 'less')) or
                         any(c.isdigit() for c in clean_word))):
                        current_seq.append(word)
                    else:
                        if len(current_seq) >= 2:
                            noun_sequences.append(' '.join(current_seq))
                        current_seq = []

                if len(current_seq) >= 2:
                    noun_sequences.append(' '.join(current_seq))

                # Add promising noun phrases as potential claims
                for np in noun_sequences:
                    if len(np) > 10 and len(np.split()) >= 3:  # Substantial phrases
                        # Check if it's not already captured
                        if not any(np.lower() in c["text"].lower() for c in claims):
                            claims.append({
                                "text": np,
                                "confidence": 0.4,  # Lower confidence for heuristic extraction
                                "word_count": len(np.split()),
                                "char_count": len(np),
                                "source_sentence": sentence
                            })

        # Limit to reasonable number of claims
        return claims[:10]  # Max 10 claims

# Global instance
claim_extractor = ClaimExtractor()