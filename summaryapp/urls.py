from django.urls import path 
from summaryapp.views import *

app_name = 'summaryapp'

urlpatterns = [
    path('session/<int:session_pk>/summary/', 
         session_summary, 
         name='session-summary'
    ),

    path('conversation/<int:conversation_pk>/summary/', 
         conversation_summary, 
         name='conversation-summary'
    ),
]
