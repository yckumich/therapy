from django.db import models
from django.contrib.auth.models import User
from django.db.models import Sum


# Create your models here.
class Conversation(models.Model):
    user = models.ForeignKey(to=User, on_delete=models.CASCADE)
    topic = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    summary_notes = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Conversation({self.topic}, user={self.user.username})"
    
    @property
    def total_duration(self):
        result = self.session_set.aggregate(total=Sum('duration'))['total']
        return result if result is not None else 0
    
    @property
    def session_count(self):
        return self.session_set.count()


class Session(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(blank=True, null=True)
    duration = models.IntegerField(blank=True, null=True)
    summary_notes = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    #Four pre/post questions
    q_pre_life_satisfaction = models.IntegerField(blank=True, null=True)
    q_pre_stress_level = models.IntegerField(blank=True, null=True)
    q_pos_sess_personal = models.IntegerField(blank=True, null=True)
    q_pos_sess_meaning = models.IntegerField(blank=True, null=True)
    q_pos_stress_level = models.IntegerField(blank=True, null=True)
    
    def __str__(self):
        return f"Session(id={self.id}, conv={self.conversation.id})"

class ChatMessage(models.Model):
    session = models.ForeignKey(Session, on_delete=models.CASCADE)
    sender = models.CharField(max_length=50, choices=[('user','User'), ('chatbot','Chatbot')])
    message_text = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_initial = models.BooleanField(default=False)
    is_termination_candidate = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.sender} Message in Session({self.session.id})"