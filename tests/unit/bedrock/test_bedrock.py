import unittest
from unittest.mock import MagicMock
from botocore.exceptions import ClientError
import json

from integrations.bedrock.validator import GroundingValidator, ReasoningFailureException
from integrations.bedrock.client import BedrockClient
from functions.timing_dispatch_agent.app import lambda_handler

class TestBedrock(unittest.TestCase):
    def setUp(self):
        self.evidence = {
            "best_candidate_mandi": {
                "market_key": "m1",
                "price": 2800.0,
                "net_value": 2600.0
            },
            "nearby_benchmark": {
                "market_key": "m2",
                "price": 2700.0,
                "net_value": 2500.0
            },
            "best_net_value_advantage": 100.0
        }
        
        self.valid_output = {
            "action": "SELL_TODAY",
            "confidence": 0.85,
            "reason_short": "You get ₹2,800 today.",
            "reason_detailed": "At 2800, transport to Nashik is profitable.",
            "voice_message": "Sell at Nashik mandi.",
            "farmer_language": "English",
            "evidence_references": ["best_candidate_mandi", "nearby_benchmark", "best_net_value_advantage"]
        }

    def test_validator_success(self):
        v = GroundingValidator(self.evidence)
        res = v.validate(self.valid_output)
        self.assertEqual(res["action"], "SELL_TODAY")

    def test_invalid_action(self):
        out = self.valid_output.copy()
        out["action"] = "BUY"
        v = GroundingValidator(self.evidence)
        with self.assertRaises(ReasoningFailureException):
            v.validate(out)

    def test_missing_required_field(self):
        out = self.valid_output.copy()
        del out["reason_short"]
        v = GroundingValidator(self.evidence)
        with self.assertRaises(ReasoningFailureException):
            v.validate(out)

    def test_invalid_confidence(self):
        out = self.valid_output.copy()
        out["confidence"] = 1.1
        v = GroundingValidator(self.evidence)
        with self.assertRaises(ReasoningFailureException):
            v.validate(out)

    def test_confidence_boundaries(self):
        v = GroundingValidator(self.evidence)
        
        out = self.valid_output.copy()
        out["confidence"] = 0.0
        v.validate(out)
        
        out["confidence"] = 1.0
        v.validate(out)

    def test_unsupported_evidence_reference(self):
        out = self.valid_output.copy()
        out["evidence_references"].append("fabricated_field")
        v = GroundingValidator(self.evidence)
        with self.assertRaises(ReasoningFailureException):
            v.validate(out)

    def test_unexpected_additional_property(self):
        out = self.valid_output.copy()
        out["new_field"] = "bad"
        v = GroundingValidator(self.evidence)
        with self.assertRaisesRegex(ReasoningFailureException, "Unexpected additional property"):
            v.validate(out)

    def test_fabricated_mandi_name(self):
        out = self.valid_output.copy()
        out["reason_short"] = "You get ₹2,800 today at FabricatedMandi."
        v = GroundingValidator(self.evidence)
        with self.assertRaisesRegex(ReasoningFailureException, "Fabricated mandi name"):
            v.validate(out)

    def test_fabricated_price(self):
        out = self.valid_output.copy()
        out["reason_short"] = "You get ₹9,999 today."
        v = GroundingValidator(self.evidence)
        with self.assertRaisesRegex(ReasoningFailureException, "Fabricated or ungrounded numeric claim: 9999"):
            v.validate(out)
            
    def test_fabricated_percentage(self):
        out = self.valid_output.copy()
        out["reason_detailed"] = "This is 10.5% better."
        v = GroundingValidator(self.evidence)
        with self.assertRaisesRegex(ReasoningFailureException, "Fabricated or ungrounded numeric claim: 10.5"):
            v.validate(out)

    def test_numeric_formatting_normalization(self):
        out = self.valid_output.copy()
        # 2,800 is parsed as 2800.0, which exists.
        out["reason_short"] = "Selling for 2,800 or ₹ 2,800.00"
        v = GroundingValidator(self.evidence)
        # Should not raise
        v.validate(out)

    def test_insufficient_evidence_zero_bedrock_calls(self):
        mock_boto = MagicMock()
        event = {
            "is_sufficient": False,
            "evidence": self.evidence,
            "_mock_boto_client": mock_boto
        }
        res = lambda_handler(event, None)
        self.assertEqual(res["action"], "NO_ACTION")
        mock_boto.converse.assert_not_called()

    def _mock_converse_response(self, payload):
        return {
            "output": {
                "message": {
                    "content": [
                        {"text": json.dumps(payload)}
                    ]
                }
            }
        }

    def test_first_retry_succeeds(self):
        mock_boto = MagicMock()
        # First call: fabricated price
        bad_out = self.valid_output.copy()
        bad_out["reason_short"] = "9999"
        
        mock_boto.converse.side_effect = [
            self._mock_converse_response(bad_out),
            self._mock_converse_response(self.valid_output)
        ]
        
        event = {
            "is_sufficient": True,
            "evidence": self.evidence,
            "_mock_boto_client": mock_boto
        }
        res = lambda_handler(event, None)
        self.assertEqual(res["recommendation"]["action"], "SELL_TODAY")
        self.assertEqual(res["attempts"], 2)

    def test_second_attempt_fails(self):
        mock_boto = MagicMock()
        bad_out = self.valid_output.copy()
        bad_out["reason_short"] = "9999"
        
        mock_boto.converse.side_effect = [
            self._mock_converse_response(bad_out),
            self._mock_converse_response(bad_out)
        ]
        
        event = {
            "is_sufficient": True,
            "evidence": self.evidence,
            "_mock_boto_client": mock_boto
        }
        res = lambda_handler(event, None)
        self.assertEqual(res["action"], "NO_STRONG_SIGNAL")
        self.assertEqual(res["error"], "REASONING_FAILURE")
        self.assertEqual(mock_boto.converse.call_count, 2)

    def test_access_denied(self):
        mock_boto = MagicMock()
        
        error_response = {'Error': {'Code': 'AccessDeniedException'}}
        mock_boto.converse.side_effect = ClientError(error_response, 'Converse')
        
        event = {
            "is_sufficient": True,
            "evidence": self.evidence,
            "_mock_boto_client": mock_boto
        }
        res = lambda_handler(event, None)
        self.assertEqual(res["action"], "NO_STRONG_SIGNAL")
        self.assertEqual(res["error"], "REASONING_FAILURE")
        self.assertIn("Unrecoverable AWS error", res["details"])
        self.assertEqual(mock_boto.converse.call_count, 1) # Non-retryable
        
    def test_throttling(self):
        mock_boto = MagicMock()
        
        error_response = {'Error': {'Code': 'ThrottlingException'}}
        mock_boto.converse.side_effect = ClientError(error_response, 'Converse')
        
        event = {
            "is_sufficient": True,
            "evidence": self.evidence,
            "_mock_boto_client": mock_boto
        }
        res = lambda_handler(event, None)
        self.assertEqual(res["action"], "NO_STRONG_SIGNAL")
        self.assertEqual(res["error"], "REASONING_FAILURE")
        self.assertEqual(mock_boto.converse.call_count, 2) # Retryable

    def test_malformed_model_output(self):
        mock_boto = MagicMock()
        
        mock_boto.converse.return_value = {
            "output": {
                "message": {
                    "content": [
                        {"text": "This is not JSON"}
                    ]
                }
            }
        }
        
        event = {
            "is_sufficient": True,
            "evidence": self.evidence,
            "_mock_boto_client": mock_boto
        }
        res = lambda_handler(event, None)
        # It's caught as a general exception (json.decoder.JSONDecodeError)
        self.assertEqual(res["action"], "NO_STRONG_SIGNAL")
        self.assertEqual(res["error"], "INTERNAL_ERROR")
