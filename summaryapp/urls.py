from django.urls import path 
from summaryapp.views import *

app_name = 'summaryapp'

urlpatterns = [
    #Conversation URL
    path('session/<int:session_pk>/summary/', 
         session_summary, 
         name='session-summary'
    ),
]
