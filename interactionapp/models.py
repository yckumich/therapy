from django.db import models
from django.contrib.auth.models import User
from django.db.models import Sum
from math import ceil
import pycountry

LANGUAGES = []
for lang in pycountry.languages:
    # Only use alpha_2 codes (like 'en', 'fr', 'de', etc.) if available
    if hasattr(lang, 'alpha_2'):
        LANGUAGES.append((lang.alpha_2, lang.name))

# Sort by language name, so the dropdown is alphabetical
LANGUAGES.sort(key=lambda x: x[1])


# Create your models here.
class Conversation(models.Model):
    user = models.ForeignKey(to=User, on_delete=models.CASCADE)
    topic = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    summary_notes = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

     # New language field with a default
    language = models.CharField(
        max_length=10,
        choices=LANGUAGES,
        default='en',
        help_text="Preferred language code"
    )

    def __str__(self):
        return f"Conversation({self.topic} (id={self.id}), user_id={self.user.username})"
    
    @property
    def total_duration(self):
        tot_time_minute = 0
        for sess in self.session_set.all():
            if sess.start_time and sess.end_time:
                tot_time_minute += (sess.end_time - sess.start_time).total_seconds() / 60

        return ceil(tot_time_minute) if tot_time_minute > 0 else None
    
    @property
    def session_count(self):
        return self.session_set.count()


class Session(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(blank=True, null=True)
    summary_notes = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    #Four pre/post questions
    q_pre_life_satisfaction = models.IntegerField(blank=True, null=True)
    q_pre_stress_level = models.IntegerField(blank=True, null=True)
    q_pos_sess_personal = models.IntegerField(blank=True, null=True)
    q_pos_sess_meaning = models.IntegerField(blank=True, null=True)
    q_pos_stress_level = models.IntegerField(blank=True, null=True)
    
    def __str__(self):
        return f"Session(id={self.id}, conv={self.conversation.id}) from user_id={self.conversation.user.username}"

    @property
    def duration(self):
        if self.start_time and self.end_time:
            diff = self.end_time - self.start_time
            minutes = diff.total_seconds() / 60
            return ceil(minutes)
        return None
    
class ChatMessage(models.Model):
    session = models.ForeignKey(Session, on_delete=models.CASCADE)
    sender = models.CharField(max_length=50, choices=[('user','User'), ('chatbot','Chatbot')])
    message_text = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_initial = models.BooleanField(default=False)
    is_end_session_prompt = models.BooleanField(default=False)
    is_final = models.BooleanField(default=False)

    def __str__(self):
        return f"Message(id={self.id}) from {self.sender} in Session({self.session.id}) from user_id={self.session.conversation.user.username}"