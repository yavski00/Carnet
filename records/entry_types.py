"""Single source of truth for medical entry types and their presentation."""


class EntryType:
    DISEASE = 'disease'
    ALLERGY = 'allergy'
    VACCINE = 'vaccine'
    ANTECEDENT = 'antecedent'


ENTRY_TYPES = (
    {
        'value': EntryType.DISEASE,
        'label': 'Maladie',
        'plural': 'Maladies',
        'icon': '🩺',
        'card_badge_class': 'bg-red-100 text-red-800',
        'table_badge_class': 'bg-red-100 text-red-700',
        'dot_class': 'bg-red-500',
        'summary_class': 'bg-red-50 border-red-100',
        'summary_count_class': 'text-red-600',
        'summary_label_class': 'text-red-500',
    },
    {
        'value': EntryType.ALLERGY,
        'label': 'Allergie',
        'plural': 'Allergies',
        'icon': '⚠️',
        'card_badge_class': 'bg-orange-100 text-orange-800',
        'table_badge_class': 'bg-orange-100 text-orange-700',
        'dot_class': 'bg-orange-500',
        'summary_class': 'bg-orange-50 border-orange-100',
        'summary_count_class': 'text-orange-600',
        'summary_label_class': 'text-orange-500',
    },
    {
        'value': EntryType.VACCINE,
        'label': 'Vaccin',
        'plural': 'Vaccins',
        'icon': '💉',
        'card_badge_class': 'bg-green-100 text-green-800',
        'table_badge_class': 'bg-green-100 text-green-700',
        'dot_class': 'bg-green-500',
        'summary_class': 'bg-green-50 border-green-100',
        'summary_count_class': 'text-green-600',
        'summary_label_class': 'text-green-500',
    },
    {
        'value': EntryType.ANTECEDENT,
        'label': 'Antécédent',
        'plural': 'Antécédents',
        'icon': '📋',
        'card_badge_class': 'bg-purple-100 text-purple-800',
        'table_badge_class': 'bg-purple-100 text-purple-700',
        'dot_class': 'bg-purple-500',
        'summary_class': 'bg-purple-50 border-purple-100',
        'summary_count_class': 'text-purple-600',
        'summary_label_class': 'text-purple-500',
    },
)

ENTRY_TYPE_CHOICES = tuple((meta['value'], meta['label']) for meta in ENTRY_TYPES)

ENTRY_TYPE_META = {meta['value']: meta for meta in ENTRY_TYPES}


def group_by_type(entries):
    """Return the entry types with the matching subset of ``entries`` attached."""
    return [
        dict(meta, entries=entries.filter(entry_type=meta['value']))
        for meta in ENTRY_TYPES
    ]
