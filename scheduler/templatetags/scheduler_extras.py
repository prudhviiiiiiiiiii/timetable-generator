from django import template

register = template.Library()


@register.filter
def get_attr(obj, attr_name):
    if obj is None or not attr_name:
        return ""
    value = getattr(obj, attr_name, "")
    if callable(value):
        value = value()
    return value
