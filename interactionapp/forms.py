from django import forms
from .models import Conversation

class ConversationCreationForm(forms.ModelForm):
    class Meta:
        model = Conversation
        fields = ['topic', 'description',]
        widgets = {
            'topic': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'E.g., "Stress Management"',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 7,
                'placeholder': 'Briefly describe the purpose or goal of this conversation...'
            })
        }

class ConversationUpdateForm(forms.ModelForm):
    class Meta:
        model = Conversation 
        fields = ['topic', 'description',]
        widgets = {
            'topic': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'E.g., "Stress Management"',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 7,
                'placeholder': 'Briefly describe the purpose or goal of this conversation...'
            })
        }