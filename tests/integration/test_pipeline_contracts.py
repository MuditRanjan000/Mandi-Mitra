import json
import unittest
from unittest.mock import patch, MagicMock
import datetime

# Import Lambda handlers
import functions.get_active_farmers.app as get_active_farmers
import functions.market_data_tool.app as market_data_tool
import functions.net_value_calculator.app as net_value_calculator
import functions.trend_signal_tool.app as trend_signal_tool
import functions.build_evidence.app as build_evidence
import functions.sufficiency_gate.app as sufficiency_gate
import functions.timing_dispatch_agent.app as timing_dispatch_agent
import functions.recommendation_logger.app as recommendation_logger

from core.models import DataStatus, TrendSignalResult

class TestPipelineContracts(unittest.TestCase):
    
    @patch('functions.get_active_farmers.app.table.scan')
    def test_get_active_farmers_contract(self, mock_scan):
        # 1. GetActiveFarmers -> MarketDataTool
        mock_scan.return_value = {
            'Items': [
                {
                    'farmer_id': 'farmer_123',
                    'crop': 'Wheat',
                    'state': 'Punjab',
                    'district': 'Ludhiana',
                    'preferred_market': 'Ludhiana APMC',
                    'distance_km': 15.0,
                    'harvest_age_days': 2.0
                }
            ]
        }
        response = get_active_farmers.lambda_handler({}, {})
        self.assertEqual(response['statusCode'], 200)
        
        farmer = response['active_farmers'][0]
        self.assertEqual(farmer['farmer_id'], 'farmer_123')
        
        # In ASL, the Map state passes 'farmer' and 'run_date' to MarketDataTool.
        # Ensure it has what's needed.
        self.assertIn('crop', farmer)
        self.assertIn('state', farmer)
        self.assertIn('district', farmer)
        self.assertIn('preferred_market', farmer)
        self.assertIn('distance_km', farmer)
        self.assertIn('harvest_age_days', farmer)
        
    @patch('functions.market_data_tool.app.AgmarknetClient.fetch_prices')
    @patch('core.repository.MarketPriceRepository')
    def test_market_data_to_net_value_and_trend(self, mock_repo_cls, mock_fetch):
        # 2. MarketDataTool -> NetValueCalculator & TrendSignalTool
        
        from core.models import PriceObservation
        # Setup mocks
        mock_repo = mock_repo_cls.return_value
        
        today = datetime.datetime.now(datetime.timezone.utc).date()
        yesterday = today - datetime.timedelta(days=1)
        two_days_ago = today - datetime.timedelta(days=2)
        
        mock_fetch.return_value = [
            PriceObservation(
                market_key="PUNJAB_LUDHIANA_LUDHIANA_APMC",
                crop="Wheat",
                price_date=today,
                modal_price_per_quintal=2200.0,
                state="Punjab",
                district="Ludhiana",
                market="Ludhiana APMC",
                source="Agmarknet",
                fetched_at=datetime.datetime.now(datetime.timezone.utc),
                age_days=0,
                data_status=DataStatus.OK
            ),
            PriceObservation(
                market_key="PUNJAB_LUDHIANA_JAGRAON_APMC",
                crop="Wheat",
                price_date=today,
                modal_price_per_quintal=2300.0,
                state="Punjab",
                district="Ludhiana",
                market="Jagraon APMC",
                source="Agmarknet",
                fetched_at=datetime.datetime.now(datetime.timezone.utc),
                age_days=0,
                data_status=DataStatus.OK
            )
        ]
        
        mock_history = [
            PriceObservation(
                market_key="PUNJAB_LUDHIANA_LUDHIANA_APMC",
                crop="Wheat",
                price_date=yesterday,
                modal_price_per_quintal=2150.0,
                state="Punjab",
                district="Ludhiana",
                market="Ludhiana APMC",
                source="Agmarknet",
                fetched_at=datetime.datetime.now(datetime.timezone.utc),
                age_days=1,
                data_status=DataStatus.OK
            ),
            PriceObservation(
                market_key="PUNJAB_LUDHIANA_LUDHIANA_APMC",
                crop="Wheat",
                price_date=two_days_ago,
                modal_price_per_quintal=2100.0,
                state="Punjab",
                district="Ludhiana",
                market="Ludhiana APMC",
                source="Agmarknet",
                fetched_at=datetime.datetime.now(datetime.timezone.utc),
                age_days=2,
                data_status=DataStatus.OK
            ),
            PriceObservation(
                market_key="PUNJAB_LUDHIANA_JAGRAON_APMC",
                crop="Wheat",
                price_date=yesterday,
                modal_price_per_quintal=2250.0,
                state="Punjab",
                district="Ludhiana",
                market="Jagraon APMC",
                source="Agmarknet",
                fetched_at=datetime.datetime.now(datetime.timezone.utc),
                age_days=1,
                data_status=DataStatus.OK
            ),
            PriceObservation(
                market_key="PUNJAB_LUDHIANA_JAGRAON_APMC",
                crop="Wheat",
                price_date=two_days_ago,
                modal_price_per_quintal=2200.0,
                state="Punjab",
                district="Ludhiana",
                market="Jagraon APMC",
                source="Agmarknet",
                fetched_at=datetime.datetime.now(datetime.timezone.utc),
                age_days=2,
                data_status=DataStatus.OK
            )
        ]
        
        def mock_get_history(mk, crop, sd, ed):
            return [h for h in mock_history if h.market_key == mk]
            
        mock_repo.get_historical_window.side_effect = mock_get_history
        
        import os
        with patch.dict(os.environ, {"AGMARKNET_API_KEY": "mock-key"}):
            event = {
                'farmer': {
                    'farmer_id': 'farmer_123',
                    'crop': 'Wheat',
                    'state': 'Punjab',
                    'district': 'Ludhiana',
                    'preferred_market': 'Ludhiana APMC',
                    'distance_km': 15.0,
                    'harvest_age_days': 2.0
                },
                'run_date': today.isoformat(),
                'state': 'Punjab',
                'district': 'Ludhiana',
                'commodity': 'Wheat',
                'market': 'Ludhiana APMC'
            }
        
            market_res = market_data_tool.lambda_handler(event, {})
        self.assertEqual(market_res['statusCode'], 200)
        
        observations = market_res['observations']
        self.assertEqual(len(observations), 6) # Today + 2 historical for 2 mandis
        
        # NetValueCalculator Contract
        nv_event = {
            'market_data': market_res,
            'farmer': event['farmer']
        }
        nv_res = net_value_calculator.lambda_handler(nv_event, {})
        self.assertEqual(nv_res['statusCode'], 200, f"NetValueCalculator failed: {nv_res}")
        self.assertIn('PUNJAB_LUDHIANA_LUDHIANA_APMC', nv_res['net_values'])
        nv = nv_res['net_values']['PUNJAB_LUDHIANA_LUDHIANA_APMC']
        self.assertEqual(nv['modal_price_per_quintal'], 2200.0) # Used latest price
        
        # TrendSignalTool Contract
        trend_event = {
            'market_data': market_res
        }
        trend_res = trend_signal_tool.lambda_handler(trend_event, {})
        self.assertEqual(trend_res['statusCode'], 200)
        self.assertIn('PUNJAB_LUDHIANA_LUDHIANA_APMC', trend_res['trends'])
        # 2100 -> 2150 -> 2200 = RISING
        self.assertEqual(trend_res['trends']['PUNJAB_LUDHIANA_LUDHIANA_APMC'], TrendSignalResult.RISING.value)

        # BuildEvidence Contract
        be_event = {
            'farmer_context': event['farmer'],
            'run_date': event['run_date'],
            'price_observations': market_res['observations'],
            'net_values': nv_res['net_values'],
            'trends': trend_res['trends']
        }
        be_res = build_evidence.lambda_handler(be_event, {})
        self.assertEqual(be_res['statusCode'], 200, f"BuildEvidence failed: {be_res}")
        evidence = be_res['evidence']
        self.assertEqual(evidence['farmer_id'], 'farmer_123')
        self.assertEqual(len(evidence['candidate_mandis']), 2)
        
        # SufficiencyGate Contract
        gate_event = {
            'evidence': evidence
        }
        gate_res = sufficiency_gate.lambda_handler(gate_event, {})
        self.assertEqual(gate_res['statusCode'], 200)
        self.assertTrue(gate_res['is_sufficient'], f"Gate was not sufficient: {gate_res} | Evidence: {evidence}")
        
        # Test Bedrock Invocation Contract (TimingDispatchAgent)
        dispatch_event = {
            'is_sufficient': gate_res['is_sufficient'],
            'evidence': evidence,
            '_mock_boto_client': MagicMock() # To prevent actual AWS call if it gets that far
        }
        
        # We'll mock the internal Bedrock client to avoid real calls, but we want to assert it IS called
        with patch('functions.timing_dispatch_agent.app.BedrockClient') as mock_bedrock_cls:
            mock_bedrock = mock_bedrock_cls.return_value
            mock_bedrock.generate_structured_recommendation.return_value = '{"action": "SELL_NOW", "reasoning": "Rising prices", "voice_message": "Sell now."}'
            
            with patch('functions.timing_dispatch_agent.app.GroundingValidator') as mock_val_cls:
                mock_val = mock_val_cls.return_value
                mock_val.validate.return_value = {"action": "SELL_NOW", "reasoning": "Rising prices", "voice_message": "Sell now."}
                
                dispatch_res = timing_dispatch_agent.lambda_handler(dispatch_event, {})
                
                self.assertEqual(dispatch_res['statusCode'], 200)
                mock_bedrock.generate_structured_recommendation.assert_called_once()
                self.assertEqual(dispatch_res['recommendation']['action'], "SELL_NOW")
                
        # Test RecommendationLogger Contract
        logger_event = {
            'farmer': event['farmer'],
            'run_date': event['run_date'],
            'dispatch_result': dispatch_res['recommendation']
        }
        
        with patch('functions.recommendation_logger.app.table.put_item') as mock_put_item:
            log_res = recommendation_logger.lambda_handler(logger_event, {})
            self.assertEqual(log_res['statusCode'], 200)
            self.assertEqual(log_res['status'], 'LOGGED')
            mock_put_item.assert_called_once()

    def test_bedrock_bypass_and_insufficient_history(self):
        # 3. Test Historical Data Flow (Insufficient History) and 4. Bedrock Bypass
        # If history < 3 days, TrendSignal == INSUFFICIENT_DATA
        # This causes SufficiencyGate == false
        
        # Create evidence manually that has insufficient history
        today = datetime.datetime.now(datetime.timezone.utc).date()
        evidence_dict = {
            'farmer_id': 'farmer_bypass',
            'crop': 'Wheat',
            'run_date': today.isoformat(),
            'harvest_urgency': 'MEDIUM',
            'assumptions_version': '1.0',
            'candidate_mandis': [
                {
                    'market_key': 'PUNJAB_LUDHIANA_LUDHIANA_APMC',
                    'modal_price': 2200.0,
                    'source': 'Agmarknet',
                    'price_date': today.isoformat(),
                    'age_days': 0,
                    'data_status': DataStatus.OK.value,
                    'trend': TrendSignalResult.INSUFFICIENT_HISTORY.value, # Insufficient
                    'distance_km': 15.0,
                    'transport_cost_estimate': 50.0,
                    'spoilage_discount_estimate': 0.0,
                    'net_price_estimate': 2150.0
                }
            ]
        }
        
        # Verify SufficiencyGate evaluates to false
        gate_res = sufficiency_gate.lambda_handler({'evidence': evidence_dict}, {})
        self.assertEqual(gate_res.get('statusCode'), 200, f"SufficiencyGate failed: {gate_res}")
        self.assertFalse(gate_res['is_sufficient'])
        
        # Verify TimingDispatchAgent bypasses Bedrock
        dispatch_event = {
            'is_sufficient': gate_res['is_sufficient'],
            'evidence': evidence_dict
        }
        
        with patch('functions.timing_dispatch_agent.app.BedrockClient') as mock_bedrock_cls:
            dispatch_res = timing_dispatch_agent.lambda_handler(dispatch_event, {})
            
            self.assertEqual(dispatch_res['statusCode'], 200)
            self.assertEqual(dispatch_res['action'], 'NO_ACTION')
            mock_bedrock_cls.return_value.generate_structured_recommendation.assert_not_called() # BEDROCK BYPASSED
            
        # Verify RecommendationLogger logs the skipped action
        logger_event = {
            'farmer': {'farmer_id': 'farmer_bypass', 'crop': 'Wheat'},
            'run_date': today.isoformat(),
            'dispatch_result': dispatch_res
        }
        
        with patch('functions.recommendation_logger.app.table.put_item') as mock_put_item:
            log_res = recommendation_logger.lambda_handler(logger_event, {})
            self.assertEqual(log_res['statusCode'], 200)
            args, kwargs = mock_put_item.call_args
            self.assertEqual(kwargs['Item']['action'], 'NO_ACTION')
            
if __name__ == '__main__':
    unittest.main()
