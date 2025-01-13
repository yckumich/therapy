from django.shortcuts import render
# from django.http import HttpResponse, HttpResponseRedirect
from django.views.generic import CreateView, DetailView, DeleteView
from django.contrib.auth.views import LoginView

from django.contrib.auth.views import PasswordChangeView
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.urls import reverse, reverse_lazy
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from .decorators import account_owner_authorship_required
has_ownership = [login_required, account_owner_authorship_required]


# Create your views here.

def landing(request):
    return render(request, 'accountapp/landing.html')

class AccountCreateView(CreateView):
    model = User 
    form_class = UserCreationForm
    success_url = reverse_lazy('accountapp:landing')
    template_name = 'accountapp/create.html'

class AccountLoginView(LoginView):
    template_name = 'accountapp/login.html'
    success_url = reverse_lazy('accountapp:landing')

@method_decorator(has_ownership, 'get')
@method_decorator(has_ownership, 'post')
class AccountUpdateView(PasswordChangeView):
    model = User
    template_name = 'accountapp/update.html'
    success_url = reverse_lazy("accountapp:detail") #-- 성공한 경우 되돌아갈 페이지 지정 함수형 view -> reverse

@method_decorator(has_ownership, 'get')
class AccountDetailView(DetailView):
    model = User
    context_object_name = 'target_user'
    template_name = 'accountapp/detail.html'