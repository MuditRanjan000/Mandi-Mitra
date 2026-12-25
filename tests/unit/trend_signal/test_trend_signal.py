import unittest
import datetime
from core.models import PriceObservation, TrendSignalResult
from core.trend_signal import calculate_trend

class TestTrendSignalTool(unittest.TestCase):
    def _create_prices(self, values: list, start_date_str: str = "2026-09-01"):
        start_date = datetime.datetime.strptime(start_date_str, "%Y-%m-%d").date()
        return [
            PriceObservation(
                market_key="m1",
                crop="tomato",
                price_date=start_date + datetime.timedelta(days=i),
                modal_price_per_quintal=val
            )
            for i, val in enumerate(values)
        ]

    def test_clearly_rising_history(self):
        prices = self._create_prices([2000, 2050, 2100, 2150, 2200])
        # Mean = 2100. Slope = 50 per day. 50/2100 = ~0.0238 (2.38%) > 0.5%
        result = calculate_trend(prices, threshold_pct_per_day=0.005)
        self.assertEqual(result, TrendSignalResult.RISING)

    def test_clearly_falling_history(self):
        prices = self._create_prices([2200, 2150, 2100, 2050, 2000])
        # Slope = -50 per day. -50/2100 = ~-0.0238 < -0.5%
        result = calculate_trend(prices, threshold_pct_per_day=0.005)
        self.assertEqual(result, TrendSignalResult.FALLING)

    def test_approximately_flat_history(self):
        prices = self._create_prices([2000, 2005, 1995, 2002, 1998])
        # Noise around 2000, slope is near zero
        result = calculate_trend(prices, threshold_pct_per_day=0.005)
        self.assertEqual(result, TrendSignalResult.FLAT)

    def test_insufficient_history(self):
        prices = self._create_prices([2000, 2100])
        # Only 2 points, default min is 3
        result = calculate_trend(prices)
        self.assertEqual(result, TrendSignalResult.INSUFFICIENT_HISTORY)
        
    def test_duplicate_dates(self):
        p1 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,1), modal_price_per_quintal=2000)
        p2 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,1), modal_price_per_quintal=2000)
        p3 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,1), modal_price_per_quintal=2000)
        result = calculate_trend([p1, p2, p3])
        # Denominator in slope calculation is 0 because all days elapsed = 0
        self.assertEqual(result, TrendSignalResult.INSUFFICIENT_HISTORY)

    def test_unsorted_dates(self):
        d1 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,1), modal_price_per_quintal=2000)
        d2 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,3), modal_price_per_quintal=2200)
        d3 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,2), modal_price_per_quintal=2100)
        # Passed in out of order
        result = calculate_trend([d2, d1, d3], threshold_pct_per_day=0.005)
        self.assertEqual(result, TrendSignalResult.RISING)

    def test_missing_dates(self):
        # Gap between days
        d1 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,1), modal_price_per_quintal=2000)
        d2 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,10), modal_price_per_quintal=2450)
        d3 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,11), modal_price_per_quintal=2500)
        # Slope = 50 per day (roughly)
        result = calculate_trend([d1, d2, d3], threshold_pct_per_day=0.005)
        self.assertEqual(result, TrendSignalResult.RISING)

    def test_invalid_prices(self):
        d1 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,1), modal_price_per_quintal=2000)
        d2 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,2), modal_price_per_quintal=-50) # Invalid
        d3 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,3), modal_price_per_quintal=0) # Invalid
        d4 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,4), modal_price_per_quintal=2150)
        d5 = PriceObservation(market_key="m1", crop="t", price_date=datetime.date(2026,9,5), modal_price_per_quintal=2200)
        
        # Valid points are d1, d4, d5 (3 points) -> 2000, 2150, 2200
        # Rising
        result = calculate_trend([d1, d2, d3, d4, d5], min_observations=3, threshold_pct_per_day=0.005)
        self.assertEqual(result, TrendSignalResult.RISING)

    def test_threshold_boundary_just_below(self):
        # We need a slope exactly < 0.5% per day.
        # Mean = 2000. 0.5% = 10 per day.
        # Let's do slope = 9.9 per day.
        # points for y = 9.9x + c -> [2000, 2009.9, 2019.8]
        prices = self._create_prices([2000, 2009.9, 2019.8])
        result = calculate_trend(prices, threshold_pct_per_day=0.005)
        self.assertEqual(result, TrendSignalResult.FLAT)

    def test_threshold_boundary_exactly_at(self):
        # slope = 10 per day.
        # points = [1990, 2000, 2010]
        # Mean = 2000, Slope = 10
        prices = self._create_prices([1990, 2000, 2010])
        result = calculate_trend(prices, threshold_pct_per_day=0.005)
        self.assertEqual(result, TrendSignalResult.FLAT)

    def test_threshold_boundary_just_above(self):
        # slope = 10.1 per day.
        # points = [1989.9, 2000, 2010.1]
        prices = self._create_prices([1989.9, 2000, 2010.1])
        result = calculate_trend(prices, threshold_pct_per_day=0.005)
        self.assertEqual(result, TrendSignalResult.RISING)

if __name__ == '__main__':
    unittest.main()
