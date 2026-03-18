from django import forms
from .models import MedicalEntry

class MedicalEntryForm(forms.ModelForm):
    class Meta:
        model = MedicalEntry
        fields = ['entry_type', 'title', 'description']
        widgets = {
            'entry_type': forms.Select(attrs={'class': 'appearance-none block w-full px-3 py-2 border border-slate-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm'}),
            'title': forms.TextInput(attrs={'class': 'appearance-none block w-full px-3 py-2 border border-slate-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm', 'placeholder': 'Ex: Paracétamol, Diabète...'}),
            'description': forms.Textarea(attrs={'class': 'appearance-none block w-full px-3 py-2 border border-slate-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm', 'rows': 4, 'placeholder': 'Détails complémentaires...'}),
        }
