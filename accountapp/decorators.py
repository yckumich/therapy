from django.contrib.auth.models import User
from django.http import HttpResponseForbidden

def account_owner_authorship_required(func):
    def decorated(request, *args, **kwargs):
        user = User.objects.get(pk=kwargs['pk'])
        if not user == request.user:
            print(f"WARNING: {request.user} is trying to apply {request} on {user} account")
            return HttpResponseForbidden()
        else:
            return func(request, *args, **kwargs)
                        
    return decorated