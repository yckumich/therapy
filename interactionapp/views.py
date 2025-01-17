from django.shortcuts import render
from django.views.generic import CreateView, DetailView, UpdateView, DeleteView, ListView
from .forms import ConversationCreationForm, ConversationUpdateForm
from .models import Conversation, Session, ChatMessage
from django.urls import reverse, reverse_lazy
from django.utils import timezone


# The function reverse is used to turn a URL pattern's name 
# (and any required arguments) into its actual URL string.



# ---------CONVERSATION VIEWS---------
class ConversationCreateView(CreateView):
    model = Conversation
    form_class = ConversationCreationForm
    template_name = 'interactionapp/conversation_create.html'

    def form_valid(self, form):
        temp_conversation = form.save(commit=False)
        temp_conversation.user = self.request.user
        temp_conversation.save()
        return super().form_valid(form)
    
    def get_success_url(self):
        # Reverse the URL name for the conversation list view.
        url = reverse('interactionapp:conversations')
        # Append the query parameter 'selected' with the newly created conversation's pk.
        return f"{url}?selected={self.object.pk}"
    

class ConversationListView(ListView):
    model = Conversation
    context_object_name = 'conversation_list'
    template_name = 'conversation_list.html'

    def get_queryset(self):
        """
        Override get_queryset to return only the conversations created by the current user.
        """
        # The current user is available as self.request.user
        return Conversation.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        '''
        This method prepares the context (data dictionary) that is sent to the template.
        '''
        context = super().get_context_data(**kwargs)
        # Check if a conversation is selected via GET parameter
        # The view looks at the URL for a query parameter named selected 
        # (for example, if the URL is ...?selected=3, then selected_pk would be '3').
        selected_pk = self.request.GET.get('selected')

        if selected_pk:
            try:
                # Get the conversation object (you may also filter by user)
                selected_conversation = Conversation.objects.get(pk=selected_pk, user=self.request.user)
                context['selected_conversation'] = selected_conversation
                # Get its associated sessions (if related name is not set, Django uses session_set by default)
                context['session_list'] = selected_conversation.session_set.all().order_by('start_time')
            except Conversation.DoesNotExist:
                context['selected_conversation'] = None
                context['session_list'] = None
        return context


class ConversationDetailView(DetailView):
    model = Conversation
    template_name = 'interactionapp/conversation_detail.html'


class ConversationUpdateView(UpdateView):
    model = Conversation
    template_name = 'interactionapp/conversation_update.html'
    context_object_name = 'target_conversation'
    form_class = ConversationUpdateForm

    def get_success_url(self):
        # Reverse the URL name for the conversation list view.
        return reverse_lazy('interactionapp:conversation-detail', kwargs={'pk': self.object.pk})
    
    
class ConversationDeleteView(DeleteView):
    model = Conversation
    success_url = reverse_lazy('interactionapp:conversations')
    context_object_name = 'target_conversation'
    template_name = 'interactionapp/conversation_delete.html'
    

# ---------SESSIONS VIEWS---------
class SessionCreateView(CreateView):
    model = Session
    template_name = 'interactionapp/session_create.html'

    def form_valid(self, form):
        conversation_id = self.kwargs.get('conversation_id')
        conversation = Conversation.objects.get(pk=conversation_id)
        form.instance.conversation = conversation
        form.instance.start_time = timezone.now()
        return super().form_valid(form)
    def get_success_url(self):
        return reverse_lazy('interaction:session_detail', kwargs={'pk': self.object.pk})
    

