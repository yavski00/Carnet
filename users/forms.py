from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User 


class PatientSignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_staff = False  # By default, signing up makes the user a patient
        if commit:
            user.save()
            # The HealthRecord will be created via a signal in the records app
        return user 
