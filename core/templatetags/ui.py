from django import template

from core.utils import money

register = template.Library()


@register.filter
def som(value):
    return f"{money(value)} so'm"


@register.filter
def initials(value):
    parts = str(value).split()
    return "".join(part[0] for part in parts[:2]).upper() or "?"


@register.simple_tag(takes_context=True)
def nav_active(context, *prefixes):
    path = context["request"].path
    return "active" if any(path.startswith(prefix) for prefix in prefixes) else ""


@register.filter
def get_item(mapping, key):
    return mapping.get(key)
