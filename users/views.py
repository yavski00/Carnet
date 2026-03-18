from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login
from .forms import PatientSignUpForm


def signup(request):
    if request.method == 'POST':
        form = PatientSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # Auto-login after signup
            messages.success(request, f"Bienvenue, {user.first_name or user.username} ! Votre dossier est prêt.")
            return redirect('records:dashboard')
    else:
        form = PatientSignUpForm()
    return render(request, 'users/signup.html', {'form': form})
