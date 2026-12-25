from typing import List

from core.models import (
    EvidenceContract, GateResult, NoActionReason, 
    ApplicationAssumptions, TrendSignalResult
)

class SufficiencyGate:
    def __init__(self, assumptions: ApplicationAssumptions):
        self.assumptions = assumptions
        
    def evaluate(self, evidence: EvidenceContract) -> GateResult:
        reasons = []
        warnings = []
        checks = {}
        
        # 1. minimum_mandis
        checks["minimum_mandis"] = len(evidence.candidate_mandis) >= 2
        if not checks["minimum_mandis"]:
            reasons.append(NoActionReason.INSUFFICIENT_MANDIS)
            
        # 2. best_candidate_available and benchmark_available
        checks["best_candidate_available"] = evidence.best_candidate_mandi is not None
        checks["benchmark_available"] = evidence.nearby_benchmark is not None
        
        if not checks["best_candidate_available"] or not checks["benchmark_available"]:
            if NoActionReason.INSUFFICIENT_MANDIS not in reasons:
                reasons.append(NoActionReason.MISSING_REQUIRED_INPUT)
                
        # 3. minimum_history (handled via trend calculation INSUFFICIENT_HISTORY)
        checks["minimum_history"] = True
        if checks["best_candidate_available"]:
            if evidence.best_candidate_mandi.trend == TrendSignalResult.INSUFFICIENT_HISTORY:
                checks["minimum_history"] = False
        if checks["benchmark_available"]:
            if evidence.nearby_benchmark.trend == TrendSignalResult.INSUFFICIENT_HISTORY:
                checks["minimum_history"] = False
                
        if not checks["minimum_history"]:
            reasons.append(NoActionReason.INSUFFICIENT_HISTORY)
            
        # 4. required_evidence_fresh
        checks["required_evidence_fresh"] = True
        max_age = self.assumptions.freshness.max_age_days_allowed
        
        if checks["best_candidate_available"]:
            age = evidence.best_candidate_mandi.age_days
            if age is None or age > max_age:
                checks["required_evidence_fresh"] = False
                
        if checks["benchmark_available"]:
            age = evidence.nearby_benchmark.age_days
            if age is None or age > max_age:
                checks["required_evidence_fresh"] = False
                
        if not checks["required_evidence_fresh"]:
            reasons.append(NoActionReason.STALE_DATA)
            
        # Final decision
        sufficient = len(reasons) == 0
        
        return GateResult(
            sufficient=sufficient,
            reasons=reasons,
            warnings=warnings,
            checks=checks
        )
