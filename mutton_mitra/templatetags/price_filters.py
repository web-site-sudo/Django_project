from django import template
from decimal import Decimal

register = template.Library()

# @register.filter
# def get_attribute(obj, day):
#     # Get the price for a specific day (e.g., day1, day2)
#     return getattr(obj, f'day{day}', 0) 
@register.filter
def get_attribute(price_obj, day):
    if not price_obj:
        return 0
    return getattr(price_obj, f'day{day}', 0)

@register.filter
def calc_offer(current_price, day1_price):
    try:
        # Convert to float if necessary
        day1 = float(day1_price)
        current = float(current_price)
        
        if day1 <= 0 or current <= 0:
            return 0
            
        if current >= day1:
            return 0
            
        percentage = ((day1 - current) / day1) * 100
        return round(percentage, 1)
        
    except (TypeError, ValueError):
        return 0