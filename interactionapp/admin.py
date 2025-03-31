from django.contrib import admin
from .models import Conversation, Session, ChatMessage, ConversationTemplate, SessionTemplate, QuestionTemplate

admin.site.register(Conversation)
admin.site.register(Session)
admin.site.register(ChatMessage)
admin.site.register(ConversationTemplate)
admin.site.register(SessionTemplate)


@admin.register(QuestionTemplate)
class QuestionTemplateAdmin(admin.ModelAdmin):
    ordering = [
        '-session_template__conversation_template__topic',  # conversation (descending)
        '-session_template__session_order',                # session # (descending)
        '-reflection_topic',                               # topic (descending)
        '-depth',                                          # depth (descending)
    ]
