from django.shortcuts import render
# from django.http import HttpResponse, HttpResponseRedirect
from django.views.generic import CreateView, DetailView
from django.contrib.auth.views import LoginView

from django.contrib.auth.views import PasswordChangeView
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.urls import reverse, reverse_lazy
from interactionapp.models import Conversation, Session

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


@login_required
def profile_view(request):
    # 1) Grab current user
    user = request.user

    # 2) Pull all conversations for this user
    conversations = Conversation.objects.filter(user=user).order_by('-created_at')

    # 3) Pull all sessions for those conversations
    # (Alternatively, you can loop through conversations, but a direct query is simpler)
    sessions = Session.objects.filter(conversation__user=user)

    # 4) Compute total time spent (in minutes) and average session length
    total_time_spent = 0
    session_count = 0

    for s in sessions:
        dur = s.duration  # uses @property from Session model
        if dur:
            total_time_spent += dur
        session_count += 1

    if session_count > 0:
        avg_session_length = round(total_time_spent / session_count, 1)
    else:
        avg_session_length = 0

    # 5) Build context for the template
    context = {
        'user': user,
        'conversations': conversations, 
        'total_time_spent': total_time_spent,
        'avg_session_length': avg_session_length,
    }

    # 6) Render the profile.html template in accountapp
    return render(request, 'accountapp/profile.html', context)
