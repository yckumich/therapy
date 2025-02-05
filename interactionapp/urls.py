from django.urls import path 
from .views.conversation import (
    ConversationCreateView,
    ConversationListView,
    ConversationDetailView,
    ConversationUpdateView,
    ConversationDeleteView,
    )
from .views.session import SessionStartView, SessionEndView
from .views.chatmessage import chat_session_view # chat_history_view

app_name = 'interactionapp'

urlpatterns = [
    #Conversation URL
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
    #Session URL
    path(
        route='sessions/start/', 
        view=SessionStartView.as_view(), 
        name='session-start'
    ),
    path(
        route='sessions/end/', 
        view=SessionEndView.as_view(), 
        name='session-end'
    ),
    #Chat URL
    path(
        route='sessions/chat/<int:session_pk>/', 
        view=chat_session_view,
        name='chat'
    ),
    # path(
    #     route='sessions/<int:session_pk>/history/', 
    #     view=chat_history_view, 
    #     name='chat-history'),

]