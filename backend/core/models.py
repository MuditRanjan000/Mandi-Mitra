from dataclasses import dataclass
from typing import List, Dict, Optional
import datetime
from enum import Enum

class TrendSignalResult(Enum):
    RISING = "RISING"
    FALLING = "FALLING"
    FLAT = "FLAT"
    INSUFFICIENT_HISTORY = "INSUFFICIENT_HISTORY"

class DataStatus(Enum):
    OK = "OK"
    STALE = "STALE"
    INSUFFICIENT = "INSUFFICIENT"

class HarvestUrgency(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    UNKNOWN = "UNKNOWN"

class NoActionReason(Enum):
    INSUFFICIENT_MANDIS = "INSUFFICIENT_MANDIS"
    INSUFFICIENT_HISTORY = "INSUFFICIENT_HISTORY"
    MISSING_REQUIRED_INPUT = "MISSING_REQUIRED_INPUT"
    STALE_DATA = "STALE_DATA"
    INVALID_EVIDENCE = "INVALID_EVIDENCE"
    CALCULATION_UNAVAILABLE = "CALCULATION_UNAVAILABLE"
    TREND_UNAVAILABLE = "TREND_UNAVAILABLE"

@dataclass
class MarketDataQuery:
    state: Optional[str] = None
    district: Optional[str] = None
    commodity: Optional[str] = None
    market: Optional[str] = None
    
@dataclass
class PriceObservation:
    market_key: str  # Canonical internal identifier derived from state, district, and market
    crop: str
    price_date: datetime.date
    modal_price_per_quintal: float
    # New provenance fields
    state: str = ""
    district: str = ""
    market: str = ""
    variety: str = ""
    grade: str = ""
    min_price_per_quintal: Optional[float] = None
    max_price_per_quintal: Optional[float] = None
    source: str = "Agmarknet"
    fetched_at: Optional[datetime.datetime] = None
    age_days: Optional[int] = None
    data_status: DataStatus = DataStatus.OK

@dataclass
class FarmerContext:
    farmer_id: str
    crop: str
    distance_km: float
    harvest_age_days: float

@dataclass
class TransportAssumptions:
    rate_per_km: float
    basis: str

@dataclass
class SpoilageAssumptions:
    discount_per_day: float
    basis: str

@dataclass
class FreshnessAssumptions:
    max_age_days_allowed: int
    basis: str

@dataclass
class HarvestUrgencyAssumptions:
    high_threshold_days: int
    low_threshold_days: int
    basis: str

@dataclass
class ApplicationAssumptions:
    version: str
    transport: TransportAssumptions
    spoilage_by_crop: Dict[str, SpoilageAssumptions]
    freshness: FreshnessAssumptions
    harvest_urgency: HarvestUrgencyAssumptions

@dataclass
class NetValueResult:
    market_key: str
    modal_price_per_quintal: float
    distance_km: float
    transport_cost_estimate: float
    transport_cost_basis: str
    spoilage_discount: float
    spoilage_basis: str
    net_price_estimate: float

@dataclass
class EvidenceMandiDetail:
    # Source Facts
    market_key: str
    modal_price: float
    source: str
    price_date: datetime.date
    fetched_at: Optional[datetime.datetime]
    data_status: DataStatus
    age_days: Optional[int]
    
    # Application Estimates
    distance_km: float
    transport_cost_estimate: float
    spoilage_discount_estimate: float
    assumption_version: str
    
    # Derived Signals
    net_price_estimate: float
    trend: Optional[TrendSignalResult]

@dataclass
class EvidenceContract:
    farmer_id: str
    crop: str
    run_date: datetime.date
    harvest_urgency: HarvestUrgency
    candidate_mandis: List[EvidenceMandiDetail]
    best_candidate_mandi: Optional[EvidenceMandiDetail]
    nearby_benchmark: Optional[EvidenceMandiDetail]
    best_net_value_advantage: Optional[float]
    excluded_mandis: Dict[str, str]

@dataclass
class GateResult:
    sufficient: bool
    reasons: List[NoActionReason]
    warnings: List[str]
    checks: Dict[str, bool]
