# from django.shortcuts import render
# from django.views.generic import CreateView, DetailView, UpdateView, DeleteView, ListView
# from .forms import ConversationCreationForm, ConversationUpdateForm
# from django.shortcuts import get_object_or_404, redirect
# from .models import Conversation, Session, ChatMessage
# from django.views.generic import TemplateView
# from django.urls import reverse, reverse_lazy
# from django.http import JsonResponse
# from django.utils import timezone
# from django.http import Http404
# import time
# import json


# # ---------CONVERSATION VIEWS---------
# class ConversationCreateView(CreateView):
#     model = Conversation
#     form_class = ConversationCreationForm
#     template_name = 'interactionapp/conversation_create.html'

#     def form_valid(self, form):
#         temp_conversation = form.save(commit=False)
#         temp_conversation.user = self.request.user
#         temp_conversation.save()
#         return super().form_valid(form)
    
#     def get_success_url(self):
#         # Reverse the URL name for the conversation list view.
#         url = reverse('interactionapp:conversations')
#         # Append the query parameter 'selected' with the newly created conversation's pk.
#         return f"{url}?selected={self.object.pk}"
    

# class ConversationListView(ListView):
#     model = Conversation
#     context_object_name = 'conversation_list'
#     template_name = 'conversation_list.html'

#     def get_queryset(self):
#         """
#         Override get_queryset to return only the conversations created by the current user.
#         """
#         # The current user is available as self.request.user
#         return Conversation.objects.filter(user=self.request.user)

#     def get_context_data(self, **kwargs):

#         '''
#         This method prepares the context (data dictionary) that is sent to the template.
#         '''
#         context = super().get_context_data(**kwargs)
#         # Check if a conversation is selected via GET parameter
#         # The view looks at the URL for a query parameter named selected 
#         # (for example, if the URL is ...?selected=3, then selected_pk would be '3').
#         selected_pk = self.request.GET.get('selected')

#         if selected_pk:
#             try:
#                 # Get the conversation object (you may also filter by user)
#                 selected_conversation = Conversation.objects.get(pk=selected_pk, user=self.request.user)
#                 context['selected_conversation'] = selected_conversation
#                 # Get its associated sessions (if related name is not set, Django uses session_set by default)
#                 context['session_list'] = selected_conversation.session_set.all().order_by('start_time')
#             except Conversation.DoesNotExist:
#                 context['selected_conversation'] = None
#                 context['session_list'] = None
#         return context


# class ConversationDetailView(DetailView):
#     model = Conversation
#     template_name = 'interactionapp/conversation_detail.html'


# class ConversationUpdateView(UpdateView):
#     model = Conversation
#     template_name = 'interactionapp/conversation_update.html'
#     context_object_name = 'target_conversation'
#     form_class = ConversationUpdateForm

#     def get_success_url(self):
#         # Reverse the URL name for the conversation list view.
#         return reverse_lazy('interactionapp:conversation-detail', kwargs={'pk': self.object.pk})
    
    
# class ConversationDeleteView(DeleteView):
#     model = Conversation
#     success_url = reverse_lazy('interactionapp:conversations')
#     context_object_name = 'target_conversation'
#     template_name = 'interactionapp/conversation_delete.html'
    

# # ---------SESSIONS VIEWS---------
# class SessionStartView(TemplateView):
#     template_name = 'interactionapp/session_start.html'

#     def get_context_data(self, **kwargs):

#         context = super().get_context_data(**kwargs)
#         # Retrieve conversation_id from GET parameters
#         conversation_id = self.request.GET.get('conversation_id')
#         if conversation_id:
#             context['conversation_id'] = conversation_id
#         else:
#             context['conversation_id'] = None
#         return context
    
#     def post(self, request, *args, **kwargs):
        
#         #retrieve conversation_id
#         conversation_id = request.GET.get('conversation_id')

#         if not conversation_id:
#             #if converation_id is missing:
#             return redirect('interactionapp:conversations')
        
#         # Get the Conversation object; ensure it belongs to the current user
#         conversation = get_object_or_404(
#             klass=Conversation,
#             pk=conversation_id,
#             user=request.user
#         )
#         #get question response
#         life_satisfaction = request.POST.get('life_satisfaction')
#         stress_level = request.POST.get('stress_level')

#         #render the same page with warning sign
#         if not (life_satisfaction and stress_level):
#             context = self.get_context_data()
#             context['error'] =  "Please answer all questions."
#             return self.render_to_response(context)
        
#         # intaniate new Session object
#         new_session = Session.objects.create(
#             conversation=conversation,
#             start_time=timezone.now(),
#             q_pre_life_satisfaction=int(life_satisfaction),
#             q_pre_stress_level=int(stress_level),
#             is_active=True,
#         )
#         # Redirect to the chatting page with the new session's primary key
#         return redirect(reverse('interactionapp:chat', kwargs={'session_pk': new_session.pk}))


# class SessionEndView(TemplateView):
#     template_name = 'interactionapp/session_end.html'

#     def get_context_data(self, **kwargs):
#         """
#         For GET requests, retrieve the session using the session_id
#         passed as a query parameter and include it in the context.
#         """
#         context = super().get_context_data(**kwargs)
#         session_id = self.request.GET.get('session_id')
#         if session_id:
#             # Ensure that the session belongs to the current user.
#             context['session'] = get_object_or_404(Session, pk=session_id, conversation__user=self.request.user)
#         else:
#             context['session'] = None
#         return context

#     def post(self, request, *args, **kwargs):
#         """
#         For POST requests, retrieve the survey responses and store them in the existing Session.
#         Then, mark the session as ended (update `end_time` and `is_active`) and redirect to the conversation list.
#         """
#         session_id = self.request.GET.get('session_id')
#         if not session_id:
#             return redirect(reverse('interactionapp:conversations'))

#         # Retrieve the session for the current user.
#         session = get_object_or_404(Session, pk=session_id, conversation__user=request.user)

#         # Get survey responses.
#         post_sess_personal = request.POST.get('post_sess_personal')
#         post_sess_meaning = request.POST.get('post_sess_meaning')
#         post_stress_level = request.POST.get('post_stress_level')

#         # Validate responses.
#         if not (post_sess_personal and post_sess_meaning and post_stress_level):
#             context = self.get_context_data()
#             context['error'] = "Please answer all questions."
#             return self.render_to_response(context)

#         # Save the survey responses in the Session.
#         # For demonstration, we save them as a JSON string in the summary_notes field.
#         survey_data = {
#             'post_sess_personal': post_sess_personal,
#             'post_sess_meaning': post_sess_meaning,
#             'post_stress_level': post_stress_level,
#         }
#         session.q_pos_sess_personal = post_sess_personal
#         session.q_pos_sess_meaning = post_sess_meaning
#         session.q_pos_stress_level = post_stress_level
#         session.summary_notes = generate_session_summary(session)
#         session.end_time = timezone.now()
#         session.is_active = False  # Mark the session as ended.
#         session.save()

#         # Redirect the user back to the conversation list view.
#         return redirect(reverse('interactionapp:conversations'))


# def generate_session_summary(session):
#     return ""


# # ---------CHAT VIEWS---------
# def process_chat_response(session, user_message_str, chatbot_message_list):
#     # Placeholder function: currently returns "Ok"
#     # Replace this with actual chatbot logic or OpenAI API calls in the future

#     if len(chatbot_message_list) % 3 == 0:
#         return session_termination_message(session, user_message_str)
#     else:
#         return session_continuation_message(session, user_message_str)


# def session_termination_message(session, message_text):
#     time.sleep(5.5)
#     # make response + ending question

#     return ChatMessage.objects.create(
#         session=session,
#         sender='chatbot',
#         message_text="Do you want to end the chat?",
#         is_termination_candidate=True
#     )

# def session_continuation_message(session, user_message_str):

#     response_message_str = "777 " * 150

#     start_time = time.perf_counter()
#     for _ in range(150):
#         time.sleep(0.01)
#     end_time = time.perf_counter()
#     elapsed_time = end_time - start_time
#     # if it takes less than 5.5 seconds to generate the response, wait for the remaining time. 
#     # Else (if it makes longer than 5.5) return the response right away.
#     if elapsed_time < 5.5:
#         time.sleep(5.5-elapsed_time)

#     # Store chatbot response
#     return ChatMessage.objects.create(
#         session=session,
#         sender='chatbot',
#         message_text=response_message_str
#     )

# def get_or_create_initial_message(conversation, session):
#     """
#     Determines and ensures the existence of an initial chat message for a session.
#     """
#     # Determine the number of prior sessions (excluding current)
#     prior_sessions = conversation.session_set.exclude(pk=session.pk).count()

#     # Determine the initial message to start the sesion
#     if prior_sessions == 0:
#         # initial_message = "Hello, this is the beginning of the new conversation."
#         initial_message = f"Hello, this is the begining of the new session and under new conversation {conversation.topic}"

#     else:
#         initial_message = f"This is {prior_sessions} session{'s' if prior_sessions > 1 else ''}."

#     _ = ChatMessage.objects.get_or_create(
#         session=session,
#         is_initial=True,  # Use this in the filtering criteria.
#         defaults={
#             'sender': 'chatbot',
#             'message_text': initial_message,
#         }
#     )
#     return initial_message

# def is_positive_response(response):
#     keywords = ['yes', 'ok', 'fine', 'end']
#     response = response.lower()
#     return any(response.startswith(kw) for kw in keywords)

# def chat_session_view(request, session_pk):
#     """
#     Handles the display and messaging for a chat session.
#     session_pk: comes from the URL. In urls.py
#     """

#     try:
#         session = Session.objects.get(pk=session_pk)
#     except Session.DoesNotExist:
#         raise Http404("No Session object matches the given query. \n(interaction:views:179)")
    
#     conversation = session.conversation
#     initial_message = get_or_create_initial_message(conversation, session)

#     if request.method == 'POST':
        
#         # # Assuming AJAX POST request with JSON data
#         try:
#             #Converts the incoming JSON string into a dictionary.
#             data = json.loads(request.body)
#             user_message_str = data.get('message', '').strip()

#             # 0) check if the message is empty string
#             if user_message_str:

#                 # 1) Store user message
#                 user_message_obj = ChatMessage.objects.create(
#                     session=session,
#                     sender='user',
#                     message_text=user_message_str
#                 )
#                 # 2) check if this is a termination message
#                 chatbot_message_list = list(session.chatmessage_set.exclude(sender='user').order_by('timestamp'))
#                 if ((chatbot_message_list[-1].is_termination_candidate == True) and
#                     (is_positive_response(user_message_str))):
#                     return JsonResponse({
#                         'message': user_message_obj.message_text,
#                         'response': """Thank you for sharing your thoughts with me today. 
#                                     Our session is coming to a close, and I truly appreciate 
#                                     your time and openness. To help us improve and better 
#                                     support you, we’ll now move to a short post-session page 
#                                     where you can share your feedback. Your insights are invaluable. 
#                                     Let’s take this next step together.""",
#                         'finish_session': True
#                         })
#                 # 3) If not reached the termination point, generate a response
#                 chatbot_message_obj = process_chat_response(
#                     session, user_message_str, 
#                     chatbot_message_list
#                     )

#                 return JsonResponse({
#                     'message': user_message_obj.message_text,
#                     'response': chatbot_message_obj.message_text,
#                     'finish_session': False
#                 })
#             # 4) If the message is empty string
#             else:
#                 #JavaScript on the client side will receive this error response
#                 return JsonResponse({'error': 'Empty message'}, status=400)
#         except json.JSONDecodeError:
#             return JsonResponse({'error': 'Invalid JSON'}, status=400)
    
#     # For GET requests, retrieve all ChatMessages for this session
#     chat_messages = session.chatmessage_set.exclude(is_initial=True).order_by('timestamp')
    
#     return render(
#         request=request, 
#         template_name='interactionapp/chatting.html', 
#         context={
#             'session': session,
#             'initial_message': initial_message,
#             'chat_messages': chat_messages,
#         })