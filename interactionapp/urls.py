from django.urls import path 
from .views.conversation import (
    ConversationCreateView,
    ConversationListView,
    ConversationDetailView,
    ConversationUpdateView,
    ConversationDeleteView,
    conversation_template_list,
    conversation_template_create,
    finalize_conversation_template,
    )
from .views.session import (
    SessionStartView, 
    SessionEndView, 
    session_template_builder, 
    edit_session_template, 
    delete_session_template
)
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

    path(
        'conversation-templates/',
        conversation_template_list,
        name='conversation-template-list'
    ),
    path(
        'conversation-templates/create/',
        conversation_template_create,
        name='conversation-template-create'
    ),
    path(
        'conversation-templates/<int:template_id>/builder/',
        session_template_builder,
        name='session-template-builder'
    ),
    path(
        'conversation-templates/<int:template_id>/finalize/',
        finalize_conversation_template,
        name='finalize-conversation-template'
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
    path(
        'conversation-templates/<int:template_id>/builder/',
        session_template_builder,
        name='session-template-builder'
    ),
    path(
        'edit-session-template/<int:session_id>/', 
         edit_session_template, 
         name='edit-session-template'
    ),
    path(
        'delete-session-template/<int:session_id>/', 
        delete_session_template, 
        name='delete-session-template'
    ),





    #Chat URL
    path(
        route='sessions/chat/<int:session_pk>/', 
        view=chat_session_view,
        name='chat'
    ),
]