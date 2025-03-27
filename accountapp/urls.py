from django.urls import path, include 
from accountapp.views import *
from django.contrib.auth.views import LogoutView


app_name = 'accountapp'
urlpatterns = [
    path(
        route='', 
        view=landing, 
        name='landing'
    ),
    path(
        route='create/', 
        view=AccountCreateView.as_view(), 
        name='create'
    ),

    path(
        route='login/', 
        view=AccountLoginView.as_view(), 
        name='login'
    ),

    path(
        route='detail/<int:pk>', #appending the primary key of a specific user 
        view=AccountDetailView.as_view(), 
        name='detail'
    ),

    path(
        route='update/<int:pk>', 
        view=AccountUpdateView.as_view(), 
        name='update'
    ),

    path(
        route='logout/', 
        view=LogoutView.as_view(), 
        name='logout'
    ),
    path(
        route='profile/', 
        view=profile_view, 
        name='profile'
    ),
]
