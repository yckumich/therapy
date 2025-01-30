from django.db import models
from interactionapp.models import Session 

class SessionAnalysis(models.Model):
    session = models.OneToOneField(
        Session, 
        on_delete=models.CASCADE,
        related_name='analysis'
    )

    # Each category stored in its own JSONField
    emos = models.JSONField(default=dict)      # ex) {"ANGER": 0, "ANX": 0, "SAD": 0, "POSEMO": 0, etc.}
    topics = models.JSONField(default=dict)    # ex) {"WORK": 1, "HOME": 2, "HEALTH": 0, ...}
    pronouns = models.JSONField(default=dict)  # ex) {"I": 3, "WE": 1, "OTHER": 0,...}
    misc_data = models.JSONField(default=dict) # ex) {"total_words": 85, "total_messages": 5, ...}

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"SessionAnalysis(session_id={self.session.id}) from user_id={self.session.conversation.user.username}"