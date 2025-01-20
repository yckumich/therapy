from django.shortcuts import render
from django.views.generic import CreateView, DetailView, UpdateView, DeleteView, ListView
from .forms import ConversationCreationForm, ConversationUpdateForm
from django.shortcuts import get_object_or_404, redirect
from .models import Conversation, Session, ChatMessage
from django.views.generic import TemplateView
from django.urls import reverse, reverse_lazy
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt  
import json
from django.utils import timezone
from django.http import Http404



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
class SessionStartView(TemplateView):
    template_name = 'interactionapp/session_start.html'

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)
        # Retrieve conversation_id from GET parameters
        conversation_id = self.request.GET.get('conversation_id')
        if conversation_id:
            context['conversation_id'] = conversation_id
        else:
            context['conversation_id'] = None
        return context
    
    def post(self, request, *args, **kwargs):
        
        #retrieve conversation_id
        conversation_id = request.GET.get('conversation_id')

        if not conversation_id:
            #if converation_id is missing:
            return redirect('interactionapp:conversations')
        
        # Get the Conversation object; ensure it belongs to the current user
        conversation = get_object_or_404(
            klass=Conversation,
            pk=conversation_id,
            user=request.user
        )
        #get question response
        life_satisfaction = request.POST.get('life_satisfaction')
        stress_level = request.POST.get('stress_level')

        #render the same page with warning sign
        if not (life_satisfaction and stress_level):
            context = self.get_context_data()
            context['error'] =  "Please answer all questions."
            return self.render_to_response(context)
        
        # intaniate new Session object
        new_session = Session.objects.create(
            conversation=conversation,
            start_time=timezone.now(),
            q_pre_life_satisfaction=int(life_satisfaction),
            q_pre_stress_level=int(stress_level),
            is_active=True,
        )
        # Redirect to the chatting page with the new session's primary key
        return redirect(reverse('interactionapp:chat', kwargs={'session_pk': new_session.pk}))

# ---------CHAT VIEWS---------
def process_chat_response(message_text):
    # Placeholder function: currently returns "Ok"
    # Replace this with actual chatbot logic or OpenAI API calls in the future
    return "Ok you have enter the message and sent it to Chatbot. Thank you for your response and I really appreciate your time. By the way, this will be very usefuly way of reducing your anxiety level and lower the stress, just to let you know. Thank you again!! Bye for now! "

def get_or_create_initial_message(conversation, session):
    """
    Determines and ensures the existence of an initial chat message for a session.
    """
    # Determine the number of prior sessions (excluding current)
    prior_sessions = conversation.session_set.exclude(pk=session.pk).count()

    # Determine the initial message to start the sesion
    if prior_sessions == 0:
        # initial_message = "Hello, this is the beginning of the new conversation."
        initial_message = "Hello"

    else:
        initial_message = f"This is {prior_sessions} session{'s' if prior_sessions > 1 else ''}."

    _ = ChatMessage.objects.get_or_create(
        session=session,
        is_initial=True,  # Use this in the filtering criteria.
        defaults={
            'sender': 'chatbot',
            'message_text': initial_message,
        }
    )

    return initial_message

def chat_session_view(request, session_pk):
    """
    Handles the display and messaging for a chat session.
    session_pk: comes from the URL. In urls.py
    """

    try:
        session = Session.objects.get(pk=session_pk)
    except Session.DoesNotExist:
        raise Http404("No Session object matches the given query. \n(interaction:views:179)")
    
    conversation = session.conversation
    initial_message = get_or_create_initial_message(conversation, session)

    if request.method == 'POST':
        # Assuming AJAX POST request with JSON data
        try:
            #Converts the incoming JSON string into a dictionary.
            data = json.loads(request.body)
            message_text = data.get('message', '').strip()
            if message_text:
                # Store user message
                user_message = ChatMessage.objects.create(
                    session=session,
                    sender='user',
                    message_text=message_text
                )
                # Generate chatbot response
                response_text = process_chat_response(message_text)

                # Store chatbot response
                chatbot_message = ChatMessage.objects.create(
                    session=session,
                    sender='chatbot',
                    message_text=response_text
                )
                return JsonResponse({
                    'message': user_message.message_text,
                    'response': chatbot_message.message_text
                })
            else:
                #JavaScript on the client side will receive this error response
                return JsonResponse({'error': 'Empty message'}, status=400)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
    
    # For GET requests, retrieve all ChatMessages for this session
    chat_messages = session.chatmessage_set.exclude(is_initial=True).order_by('timestamp')
    
    return render(
        request=request, 
        template_name='interactionapp/chatting.html', 
        context={
            'session': session,
            'initial_message': initial_message,
            'chat_messages': chat_messages,
        })