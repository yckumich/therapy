from django.urls import path, include 
from accountapp.views import *

app_name = 'accountapp'
urlpatterns = [
    path(
        route='', 
        view=hello_world, 
        name='hello_world'
    ),
]
