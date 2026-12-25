from typing import List
from core.models import PriceObservation, TrendSignalResult

def calculate_trend(prices: List[PriceObservation], min_observations: int = 3, threshold_pct_per_day: float = 0.005) -> TrendSignalResult:
    """
    Calculates the price trend using a deterministic linear regression slope over time.
    
    Args:
        prices: List of PriceObservation objects.
        min_observations: Minimum valid data points required to calculate a trend.
        threshold_pct_per_day: The percentage change per day (relative to the mean price) 
                               required to classify as RISING or FALLING.
                               
    Returns:
        TrendSignalResult Enum (RISING, FALLING, FLAT, INSUFFICIENT_HISTORY)
    """
    # 1. Filter out invalid/missing prices and sort chronologically
    valid_prices = [p for p in prices if p.modal_price_per_quintal > 0 and p.price_date is not None]
    valid_prices.sort(key=lambda p: p.price_date)
    
    # 2. Check for sufficient history
    if len(valid_prices) < min_observations:
        return TrendSignalResult.INSUFFICIENT_HISTORY
        
    first_date = valid_prices[0].price_date
    days_elapsed = [(p.price_date - first_date).days for p in valid_prices]
    
    # If all observations are on the exact same day, we can't establish a time trend
    if days_elapsed[-1] == 0:
        return TrendSignalResult.INSUFFICIENT_HISTORY
        
    # 3. Simple Linear Regression (y = mx + c)
    n = len(valid_prices)
    sum_x = sum(days_elapsed)
    sum_y = sum(p.modal_price_per_quintal for p in valid_prices)
    sum_xy = sum(x * p.modal_price_per_quintal for x, p in zip(days_elapsed, valid_prices))
    sum_x2 = sum(x ** 2 for x in days_elapsed)
    
    denominator = (n * sum_x2) - (sum_x ** 2)
    if denominator == 0:
        return TrendSignalResult.FLAT
        
    slope = (n * sum_xy - sum_x * sum_y) / denominator
    
    # 4. Normalize slope by mean price to get percentage change per day
    mean_price = sum_y / n
    if mean_price == 0:
        return TrendSignalResult.FLAT
        
    slope_pct = slope / mean_price
    
    # 5. Classify based on thresholds
    # We round slope_pct slightly to avoid float precision edge cases exactly on the boundary
    slope_pct = round(slope_pct, 6)
    
    if slope_pct > threshold_pct_per_day:
        return TrendSignalResult.RISING
    elif slope_pct < -threshold_pct_per_day:
        return TrendSignalResult.FALLING
    else:
        return TrendSignalResult.FLAT
