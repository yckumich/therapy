from django import forms
from .models import Conversation

class ConversationCreationForm(forms.ModelForm):
    class Meta:
        model = Conversation
        fields = ['topic', 'description', 'language']
        widgets = {
            'topic': forms.TextInput(attrs={
                'class': 'form-control',
                # 'placeholder': 'E.g., "Stress Management"',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 7,
                'placeholder': "A brief explanation about why you're creating this conversation. This could include your goals, concerns, or any helpful context...",
            }),
            'language': forms.Select(attrs={
                'class': 'form-select'
            }),
        }

class ConversationUpdateForm(forms.ModelForm):
    class Meta:
        model = Conversation 
        fields = ['topic', 'description','language']
        widgets = {
            'topic': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'E.g., "Stress Management"',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 7,
                'placeholder': "A brief explanation about why you're creating this conversation. This could include your goals, concerns, or any helpful context...",
            }),
            'language': forms.Select(attrs={
                'class': 'form-select'
            }),
        }