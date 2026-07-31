from django import forms
from .models import MedicalEntry

FIELD_CLASSES = (
    'appearance-none block w-full px-3 py-2 border border-slate-300 rounded-md shadow-sm '
    'focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm'
)


class MedicalEntryForm(forms.ModelForm):
    class Meta:
        model = MedicalEntry
        fields = ['entry_type', 'title', 'description']
        widgets = {
            'entry_type': forms.Select(attrs={'class': FIELD_CLASSES}),
            'title': forms.TextInput(attrs={'class': FIELD_CLASSES, 'placeholder': 'Ex: Paracétamol, Diabète...'}),
            'description': forms.Textarea(attrs={'class': FIELD_CLASSES, 'rows': 4, 'placeholder': 'Détails complémentaires...'}),
        }
