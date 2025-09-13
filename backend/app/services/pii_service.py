"""
PII detection and redaction service using Presidio
"""
import logging
from typing import Dict, List, Any, Optional, Tuple
import re
from dataclasses import dataclass

# Presidio imports (will be installed)
try:
    from presidio_analyzer import AnalyzerEngine
    from presidio_anonymizer import AnonymizerEngine
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    PRESIDIO_AVAILABLE = True
except ImportError:
    PRESIDIO_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("Presidio not available - using fallback PII detection")

logger = logging.getLogger(__name__)

@dataclass
class PIIEntity:
    """PII entity detection result"""
    entity_type: str
    start: int
    end: int
    confidence: float
    text: str

@dataclass
class PIIResult:
    """PII detection and redaction result"""
    contains_pii: bool
    entities: List[PIIEntity]
    redacted_text: Optional[str] = None
    confidence_score: float = 0.0
    processing_time: float = 0.0

class PIIService:
    """
    PII detection and redaction service
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.analyzer = None
        self.anonymizer = None
        
        # PII detection settings
        self.min_confidence = self.config.get("min_confidence", 0.7)
        self.supported_entities = self.config.get("supported_entities", [
            "PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "SSN", "CREDIT_CARD",
            "IBAN_CODE", "IP_ADDRESS", "DATE_TIME", "LOCATION", "ORGANIZATION"
        ])
        self.language = self.config.get("language", "en")
        
        # Redaction settings
        self.redaction_method = self.config.get("redaction_method", "replace")  # replace, mask, remove
        self.replacement_text = self.config.get("replacement_text", "[REDACTED]")
        
        # Initialize Presidio if available
        if PRESIDIO_AVAILABLE:
            try:
                self._initialize_presidio()
                logger.info("✅ Presidio PII service initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Presidio: {e}")
                PRESIDIO_AVAILABLE = False
        
        if not PRESIDIO_AVAILABLE:
            logger.warning("Using fallback regex-based PII detection")
    
    def _initialize_presidio(self) -> None:
        """Initialize Presidio analyzer and anonymizer"""
        # Configure NLP engine
        nlp_configuration = {
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": self.language, "model_name": "en_core_web_sm"}],
        }
        
        try:
            nlp_engine_provider = NlpEngineProvider(nlp_configuration=nlp_configuration)
            nlp_engine = nlp_engine_provider.create_engine()
            
            # Initialize analyzer
            self.analyzer = AnalyzerEngine(nlp_engine=nlp_engine)
            
            # Initialize anonymizer
            self.anonymizer = AnonymizerEngine()
            
        except Exception as e:
            logger.warning(f"Failed to initialize Presidio with spaCy, using default: {e}")
            # Fallback to default configuration
            self.analyzer = AnalyzerEngine()
            self.anonymizer = AnonymizerEngine()
    
    async def detect_pii(self, text: str, **kwargs) -> PIIResult:
        """
        Detect PII in text
        
        Args:
            text: Text to analyze
            **kwargs: Additional parameters
            
        Returns:
            PIIResult with detection results
        """
        import time
        start_time = time.time()
        
        try:
            if PRESIDIO_AVAILABLE and self.analyzer:
                return await self._detect_pii_presidio(text, **kwargs)
            else:
                return await self._detect_pii_fallback(text, **kwargs)
                
        except Exception as e:
            logger.error(f"PII detection failed: {e}")
            return PIIResult(
                contains_pii=False,
                entities=[],
                confidence_score=0.0,
                processing_time=time.time() - start_time
            )
    
    async def _detect_pii_presidio(self, text: str, **kwargs) -> PIIResult:
        """Detect PII using Presidio"""
        import time
        start_time = time.time()
        
        # Analyze text
        results = self.analyzer.analyze(
            text=text,
            entities=kwargs.get("entities", self.supported_entities),
            language=kwargs.get("language", self.language)
        )
        
        # Filter by confidence
        min_confidence = kwargs.get("min_confidence", self.min_confidence)
        filtered_results = [r for r in results if r.score >= min_confidence]
        
        # Convert to PIIEntity objects
        entities = []
        for result in filtered_results:
            entity = PIIEntity(
                entity_type=result.entity_type,
                start=result.start,
                end=result.end,
                confidence=result.score,
                text=text[result.start:result.end]
            )
            entities.append(entity)
        
        # Calculate overall confidence
        confidence_score = 0.0
        if entities:
            confidence_score = sum(e.confidence for e in entities) / len(entities)
        
        processing_time = time.time() - start_time
        
        return PIIResult(
            contains_pii=len(entities) > 0,
            entities=entities,
            confidence_score=confidence_score,
            processing_time=processing_time
        )
    
    async def _detect_pii_fallback(self, text: str, **kwargs) -> PIIResult:
        """Fallback PII detection using regex patterns"""
        import time
        start_time = time.time()
        
        entities = []
        
        # Define regex patterns for common PII
        patterns = {
            "EMAIL_ADDRESS": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            "PHONE_NUMBER": r'(\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})',
            "SSN": r'\b\d{3}-?\d{2}-?\d{4}\b',
            "CREDIT_CARD": r'\b(?:\d{4}[-\s]?){3}\d{4}\b',
            "IP_ADDRESS": r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'
        }
        
        for entity_type, pattern in patterns.items():
            if entity_type in kwargs.get("entities", self.supported_entities):
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    entity = PIIEntity(
                        entity_type=entity_type,
                        start=match.start(),
                        end=match.end(),
                        confidence=0.8,  # Fixed confidence for regex
                        text=match.group()
                    )
                    entities.append(entity)
        
        # Calculate confidence
        confidence_score = 0.8 if entities else 0.0
        processing_time = time.time() - start_time
        
        return PIIResult(
            contains_pii=len(entities) > 0,
            entities=entities,
            confidence_score=confidence_score,
            processing_time=processing_time
        )
    
    async def redact_pii(self, text: str, pii_result: PIIResult = None, **kwargs) -> PIIResult:
        """
        Redact PII in text
        
        Args:
            text: Text to redact
            pii_result: Previous PII detection result (optional)
            **kwargs: Additional parameters
            
        Returns:
            PIIResult with redacted text
        """
        import time
        start_time = time.time()
        
        try:
            # Detect PII if not provided
            if pii_result is None:
                pii_result = await self.detect_pii(text, **kwargs)
            
            if not pii_result.contains_pii:
                pii_result.redacted_text = text
                return pii_result
            
            if PRESIDIO_AVAILABLE and self.anonymizer:
                redacted_text = await self._redact_pii_presidio(text, pii_result, **kwargs)
            else:
                redacted_text = await self._redact_pii_fallback(text, pii_result, **kwargs)
            
            pii_result.redacted_text = redacted_text
            pii_result.processing_time += time.time() - start_time
            
            return pii_result
            
        except Exception as e:
            logger.error(f"PII redaction failed: {e}")
            pii_result.redacted_text = text  # Return original text on error
            return pii_result
    
    async def _redact_pii_presidio(self, text: str, pii_result: PIIResult, **kwargs) -> str:
        """Redact PII using Presidio"""
        # Convert PIIEntity objects back to Presidio format
        presidio_results = []
        for entity in pii_result.entities:
            from presidio_analyzer import RecognizerResult
            result = RecognizerResult(
                entity_type=entity.entity_type,
                start=entity.start,
                end=entity.end,
                score=entity.confidence
            )
            presidio_results.append(result)
        
        # Configure anonymization
        redaction_method = kwargs.get("redaction_method", self.redaction_method)
        replacement_text = kwargs.get("replacement_text", self.replacement_text)
        
        if redaction_method == "replace":
            operators = {"DEFAULT": {"type": "replace", "new_value": replacement_text}}
        elif redaction_method == "mask":
            operators = {"DEFAULT": {"type": "mask", "masking_char": "*", "chars_to_mask": -1}}
        else:  # remove
            operators = {"DEFAULT": {"type": "replace", "new_value": ""}}
        
        # Anonymize text
        anonymized_result = self.anonymizer.anonymize(
            text=text,
            analyzer_results=presidio_results,
            operators=operators
        )
        
        return anonymized_result.text
    
    async def _redact_pii_fallback(self, text: str, pii_result: PIIResult, **kwargs) -> str:
        """Fallback PII redaction"""
        redacted_text = text
        replacement_text = kwargs.get("replacement_text", self.replacement_text)
        
        # Sort entities by start position (descending) to avoid position shifts
        sorted_entities = sorted(pii_result.entities, key=lambda x: x.start, reverse=True)
        
        for entity in sorted_entities:
            redacted_text = (
                redacted_text[:entity.start] + 
                replacement_text + 
                redacted_text[entity.end:]
            )
        
        return redacted_text
    
    async def analyze_document(self, content: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Comprehensive PII analysis of document content
        
        Args:
            content: Document content
            metadata: Document metadata
            
        Returns:
            Analysis results
        """
        try:
            # Detect PII
            pii_result = await self.detect_pii(content)
            
            # Redact if PII found
            if pii_result.contains_pii:
                pii_result = await self.redact_pii(content, pii_result)
            
            # Analyze metadata for PII (email headers, etc.)
            metadata_pii = []
            if metadata:
                sensitive_fields = ["email_from", "email_to", "email_cc", "author"]
                for field in sensitive_fields:
                    if field in metadata and metadata[field]:
                        field_content = str(metadata[field])
                        field_result = await self.detect_pii(field_content)
                        if field_result.contains_pii:
                            metadata_pii.extend(field_result.entities)
            
            # Compile results
            analysis_result = {
                "contains_pii": pii_result.contains_pii or len(metadata_pii) > 0,
                "pii_entities": [
                    {
                        "type": e.entity_type,
                        "confidence": e.confidence,
                        "location": "content"
                    } for e in pii_result.entities
                ] + [
                    {
                        "type": e.entity_type,
                        "confidence": e.confidence,
                        "location": "metadata"
                    } for e in metadata_pii
                ],
                "redacted_content": pii_result.redacted_text,
                "confidence_score": pii_result.confidence_score,
                "processing_time": pii_result.processing_time,
                "entity_counts": self._count_entities(pii_result.entities + metadata_pii)
            }
            
            return analysis_result
            
        except Exception as e:
            logger.error(f"Document PII analysis failed: {e}")
            return {
                "contains_pii": False,
                "error": str(e),
                "pii_entities": [],
                "redacted_content": content,
                "confidence_score": 0.0,
                "processing_time": 0.0,
                "entity_counts": {}
            }
    
    def _count_entities(self, entities: List[PIIEntity]) -> Dict[str, int]:
        """Count entities by type"""
        counts = {}
        for entity in entities:
            counts[entity.entity_type] = counts.get(entity.entity_type, 0) + 1
        return counts
    
    def get_supported_entities(self) -> List[str]:
        """Get list of supported PII entity types"""
        return self.supported_entities.copy()
    
    def is_available(self) -> bool:
        """Check if PII service is available"""
        return PRESIDIO_AVAILABLE and self.analyzer is not None
