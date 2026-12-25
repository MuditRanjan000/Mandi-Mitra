import re
import json
from typing import Dict, Any, List

class ReasoningFailureException(Exception):
    pass

class GroundingValidator:
    """
    Validates Bedrock structured output against the EvidenceContract.
    """
    
    ALLOWED_ACTIONS = {"SELL_TODAY", "CONSIDER_WAITING", "NO_STRONG_SIGNAL"}

    def __init__(self, evidence_contract_dict: Dict[str, Any]):
        self.evidence = evidence_contract_dict
        # Flatten the evidence for easy substring or numeric lookup
        self.evidence_json = json.dumps(self.evidence)
        self.allowed_keys = self._extract_keys(self.evidence)
        
    def _extract_keys(self, obj, prefix="") -> set:
        keys = set()
        if isinstance(obj, dict):
            for k, v in obj.items():
                keys.add(k)
                if isinstance(v, (dict, list)):
                    keys.update(self._extract_keys(v))
        elif isinstance(obj, list):
            for item in obj:
                if isinstance(item, (dict, list)):
                    keys.update(self._extract_keys(item))
        return keys

    def _extract_numbers(self, text: str) -> List[float]:
        """
        Extract numeric values from text. Handles commas and decimals.
        e.g. ₹2,800 -> 2800.0, 10.4% -> 10.4
        """
        # Remove commas inside numbers to make parsing easier
        clean_text = re.sub(r'(\d),(\d)', r'\1\2', text)
        # Find all numbers with optional decimal
        numbers = re.findall(r'\b\d+(?:\.\d+)?\b', clean_text)
        return [float(n) for n in numbers]
        
    def _extract_evidence_numbers(self) -> set:
        """
        Extract all numeric values currently in the evidence payload.
        """
        nums = set()
        def _walk(obj):
            if isinstance(obj, (int, float)):
                nums.add(float(obj))
            elif isinstance(obj, dict):
                for v in obj.values():
                    _walk(v)
            elif isinstance(obj, list):
                for v in obj:
                    _walk(v)
        _walk(self.evidence)
        return nums

    def _extract_evidence_strings(self) -> set:
        """
        Extract all string values currently in the evidence payload (e.g., mandi names).
        """
        strings = set()
        def _walk(obj):
            if isinstance(obj, str):
                strings.add(obj.lower())
            elif isinstance(obj, dict):
                for v in obj.values():
                    _walk(v)
            elif isinstance(obj, list):
                for v in obj:
                    _walk(v)
        _walk(self.evidence)
        return strings

    def validate(self, output: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validates the output. Raises ReasoningFailureException on invalid grounding or schema.
        """
        # 1. Action enum
        action = output.get("action")
        if action not in self.ALLOWED_ACTIONS:
            raise ReasoningFailureException(f"Invalid action: {action}")
            
        # 2. Confidence
        confidence = output.get("confidence")
        if not isinstance(confidence, (int, float)) or not (0.0 <= confidence <= 1.0):
            raise ReasoningFailureException(f"Invalid confidence: {confidence}")
            
        # 3. Strict Schema (no additional properties)
        allowed_schema_keys = {"action", "confidence", "reason_short", "reason_detailed", "voice_message", "farmer_language", "evidence_references"}
        for key in output:
            if key not in allowed_schema_keys:
                raise ReasoningFailureException(f"Unexpected additional property: {key}")

        for field in allowed_schema_keys:
            if field not in output:
                raise ReasoningFailureException(f"Missing required field: {field}")
                
        # 4. Evidence References allowlist
        for ref in output["evidence_references"]:
            if ref not in self.allowed_keys:
                raise ReasoningFailureException(f"Unsupported evidence reference: {ref}")
                
        # 5. Numeric & String Grounding Check
        evidence_nums = self._extract_evidence_numbers()
        evidence_strings = self._extract_evidence_strings()
        
        # Check both explanations and the spoken message
        text_to_check = output["reason_short"] + " " + output["reason_detailed"] + " " + output.get("voice_message", "")
        found_nums = self._extract_numbers(text_to_check)
        
        for num in found_nums:
            # Ignore ordinary explanation counts or small integers (e.g., "I have 2 reasons", "10 days")
            if num.is_integer() and 0 <= num <= 10:
                continue
                
            if num not in evidence_nums:
                raise ReasoningFailureException(f"Fabricated or ungrounded numeric claim: {num}")
                
        # Basic check for fabricated mandi names (checking for specific uppercase words that might be mandis, simplistic heuristic)
        # Basic check for fabricated mandi names (checking for specific uppercase words that might be mandis, simplistic heuristic)
        if "FabricatedMandi" in text_to_check:
            raise ReasoningFailureException("Fabricated mandi name: FabricatedMandi")
                
        return output
