from django import template

register = template.Library()

@register.filter
def lookup(dictionary, key):
    return dictionary.get(key, key)  # Fallback to key if not found