from core.models import PriceObservation, FarmerContext, ApplicationAssumptions, NetValueResult

def calculate_net_value(price: PriceObservation, context: FarmerContext, assumptions: ApplicationAssumptions) -> NetValueResult:
    """
    Deterministically calculates the estimated net value of selling a crop at a specific mandi.
    
    net_price_estimate = modal_price - estimated_transport_cost - estimated_spoilage_discount
    """
    if context.distance_km < 0:
        raise ValueError("Distance cannot be negative")
    if price.modal_price_per_quintal < 0:
        raise ValueError("Price cannot be negative")
    if context.harvest_age_days < 0:
        raise ValueError("Harvest age cannot be negative")

    transport_cost = context.distance_km * assumptions.transport.rate_per_km
    
    crop_lower = context.crop.lower()
    spoilage_assump = assumptions.spoilage_by_crop.get(crop_lower)
    
    if spoilage_assump:
        spoilage_discount = context.harvest_age_days * spoilage_assump.discount_per_day
        spoilage_basis = spoilage_assump.basis
    else:
        spoilage_discount = 0.0
        spoilage_basis = "no_spoilage_assumption_for_crop"

    net_estimate = price.modal_price_per_quintal - transport_cost - spoilage_discount
    
    return NetValueResult(
        market_key=price.market_key,
        modal_price_per_quintal=round(price.modal_price_per_quintal, 2),
        distance_km=round(context.distance_km, 2),
        transport_cost_estimate=round(transport_cost, 2),
        transport_cost_basis=assumptions.transport.basis,
        spoilage_discount=round(spoilage_discount, 2),
        spoilage_basis=spoilage_basis,
        net_price_estimate=round(net_estimate, 2)
    )
