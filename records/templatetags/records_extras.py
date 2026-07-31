from django import template

from ..entry_types import ENTRY_TYPE_META

register = template.Library()


@register.filter
def entry_type_meta(entry_type):
    """Presentation metadata (label, icon, badge classes) for an entry type."""
    return ENTRY_TYPE_META.get(entry_type, {})
