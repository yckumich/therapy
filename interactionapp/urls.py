from django.urls import path, include 
from interactionapp.views import *
from .views import (
    ConversationCreateView,
    ConversationListView,
    ConversationDetailView,
    ConversationUpdateView,
    ConversationDeleteView,
    SessionCreateView,
)


app_name = 'interactionapp'
urlpatterns = [
    path(
        route='conversations/', 
        view=ConversationListView.as_view(), 
        name='conversations'
    ),
    path(
        route='conversations/create/', 
        view=ConversationCreateView.as_view(), 
        name='conversation-create'
    ),
    path(
        route='conversations/detail/<int:pk>/', 
         view=ConversationDetailView.as_view(), 
         name='conversation-detail'
    ),
    path(
        route='conversations/update/<int:pk>/', 
         view=ConversationUpdateView.as_view(), 
         name='conversation-update'
    ),
    path(
        route='conversations/delete/<int:pk>', 
        view=ConversationDeleteView.as_view(), 
        name='conversation-delete'
    ),
]