from django.db import models
from interactionapp.models import Session 

class SessionAnalysis(models.Model):
    session = models.OneToOneField(
        Session, 
        on_delete=models.CASCADE,
        related_name='analysis'
    )

    # ==== EMOTIONS (INT) ====
    
    emo_anger = models.PositiveIntegerField(default=0)
    emo_anx = models.PositiveIntegerField(default=0)
    emo_sad = models.PositiveIntegerField(default=0)
    emo_posemo = models.PositiveIntegerField(default=0)
    emo_negemo = models.PositiveIntegerField(default=0)
    emo_joy = models.PositiveIntegerField(default=0)
    emo_fear = models.PositiveIntegerField(default=0)

    # ==== TOPICS (INT) ====
    topic_work = models.PositiveIntegerField(default=0)
    topic_money = models.PositiveIntegerField(default=0)
    topic_home = models.PositiveIntegerField(default=0)
    topic_health = models.PositiveIntegerField(default=0)
    topic_family = models.PositiveIntegerField(default=0)
    topic_friend = models.PositiveIntegerField(default=0)
    topic_political = models.PositiveIntegerField(default=0)
    topic_purpose = models.PositiveIntegerField(default=0)
    topic_order = models.PositiveIntegerField(default=0)
    topic_justice = models.PositiveIntegerField(default=0)

    # ==== PRONOUNS (INT) ====
    pron_i = models.PositiveIntegerField(default=0)
    pron_we = models.PositiveIntegerField(default=0)
    pron_other = models.PositiveIntegerField(default=0)
    pron_shehe = models.PositiveIntegerField(default=0)
    pron_ipron = models.PositiveIntegerField(default=0)

    # ==== MISC DATA (INT) ====
    total_words = models.PositiveIntegerField(default=0)
    total_messages = models.PositiveIntegerField(default=0)
    pre_life_satisfaction = models.PositiveIntegerField(default=1)
    pre_stress_level = models.PositiveIntegerField(default=1)
    post_sess_personal = models.PositiveIntegerField(default=1)
    post_sess_meaning = models.PositiveIntegerField(default=1)
    post_stress_level = models.PositiveIntegerField(default=1)
    
    score_self_reflection = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"SessionAnalysis(session_id={self.session.id}) " \
               f"from user_id={self.session.conversation.user.username}"