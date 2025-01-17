from django.contrib import admin
from .models import Conversation, Session, ChatMessage

admin.site.register(Conversation)
admin.site.register(Session)
admin.site.register(ChatMessage)