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



## For SME-constructed conversation ##
class ConversationTemplate(models.Model):
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)

    topic = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # A field that indicates if it's visible to other SMEs
    is_visible = models.BooleanField(default=True)

    def __str__(self):
        return (
            f"[ConversationTemplate: {self.topic}] "
            f"[Created by: {self.created_by}]")

class SessionTemplate(models.Model):
    conversation_template = models.ForeignKey(ConversationTemplate, on_delete=models.CASCADE)
    planned_duration = models.IntegerField(default=0, help_text="Session length in minutes")
    session_notes = models.TextField(blank=True, null=True)
    session_order = models.PositiveIntegerField(default=1)

    def __str__(self):
        return (
                    f"[ID: {self.id}] "
                    f"[Order: {self.session_order}] "
                    f"[ConversationTemplate: {self.conversation_template.topic}]"
                )


class QuestionTemplate(models.Model):
    session_template = models.ForeignKey(SessionTemplate, on_delete=models.CASCADE)
    depth = models.PositiveIntegerField(default=0, help_text="Exploration level")
    question_text = models.TextField()
    question_order = models.PositiveIntegerField(default=0)
    
    reflection_type = models.CharField(
        max_length=50,
        choices=[
            ('Topic', 'Topic'),
            ('Emotion', 'Emotion'),
            ('Pronoun', 'Pronoun'),
            ('Generic', 'Generic'),
            ('Main', 'Main')
        ],
        help_text="High-level reflection type",
        default='Generic',

    )
    reflection_theme = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Optional subcategory within the reflection type (e.g., Finance, Family, Anger)"
    )

    def __str__(self):
        return (
            f"[Conversation: {self.session_template.conversation_template.topic}] "
            f"[Session #{self.session_template.session_order}] "
            f"[Type: {self.reflection_type}] "
            f"[Theme: {self.reflection_theme}] "
            f"[Depth: {self.depth}]"
        )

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
        return f"[Conversation: {self.topic}] [User: {self.user}]"

    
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
    session_template = models.ForeignKey(
        SessionTemplate, on_delete=models.SET_NULL, null=True, blank=True,
    )
    start_time = models.DateTimeField(blank=True, null=True)
    end_time = models.DateTimeField(blank=True, null=True)
    summary_notes = models.TextField(blank=True, null=True)
    planned_duration = models.IntegerField(default=0)
    current_allowed_duration =  models.IntegerField(default=0)
    session_order = models.PositiveIntegerField(default=1)
    session_notes = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    #Four pre/post questions
    q_pre_life_satisfaction = models.IntegerField(blank=True, null=True)
    q_pre_stress_level = models.IntegerField(blank=True, null=True)
    q_pos_sess_personal = models.IntegerField(blank=True, null=True)
    q_pos_sess_meaning = models.IntegerField(blank=True, null=True)
    q_pos_stress_level = models.IntegerField(blank=True, null=True)
    
    def __str__(self):
        return (f"[Session: {self.id}] "
                f"[Conversation: {self.conversation.topic}]" 
                f"[User: {self.conversation.user.username}]"
                )
    @property
    def duration(self):
        if self.start_time and self.end_time:
            diff = self.end_time - self.start_time
            minutes = diff.total_seconds() / 60
            return ceil(minutes)
        return None


class SessionQuestion(models.Model):
    session = models.ForeignKey(Session, on_delete=models.CASCADE)
    depth = models.PositiveIntegerField(default=0)
    question_text = models.TextField()
    question_order = models.PositiveIntegerField(default=0)
    is_asked = models.BooleanField(default=False)

    reflection_type = models.CharField(
        max_length=50,
        choices=[
            ('Topic', 'Topic'),
            ('Emotion', 'Emotion'),
            ('Pronoun', 'Pronoun'),
            ('Generic', 'Generic'),
            ('Main', 'Main')
        ],
        default='Generic',

    )

    reflection_theme = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    def __str__(self):
        return f"[Session {self.session.id}] {self.question_text}"


class ChatMessage(models.Model):
    session = models.ForeignKey(Session, on_delete=models.CASCADE)
    sender = models.CharField(max_length=10, choices=[
        ('user', 'User'),
        ('chatbot', 'Chatbot'),
    ])    
    message_text = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_initial = models.BooleanField(default=False)
    is_end_session_prompt = models.BooleanField(default=False)
    is_final = models.BooleanField(default=False)

    # Optional link to the question that generated this response (only chatbot)
    question_ref = models.ForeignKey(
        to=SessionQuestion,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    def __str__(self):
        return f"{self.sender.title()} | Session #{self.session.id}: {self.message_text[:50]}"
    














