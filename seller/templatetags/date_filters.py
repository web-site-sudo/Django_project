from django import template
from datetime import datetime, timedelta

register = template.Library()

@register.filter
def days_from_now(days):
    try:
        days = int(days) - 1  # Adjust for day1 being today
        return datetime.today() + timedelta(days=days)
    except (ValueError, TypeError):
        return datetime.today()
        