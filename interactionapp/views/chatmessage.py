from django.shortcuts import render
from ..models import Session, ChatMessage
from django.http import JsonResponse
from django.http import Http404
import time
import json

# ---------CHAT VIEWS---------
def process_chat_response(session, user_message_str, chatbot_message_list):
    # Placeholder function: currently returns "Ok"
    # Replace this with actual chatbot logic or OpenAI API calls in the future

    if len(chatbot_message_list) % 6 == 0:
        return session_termination_message(session, user_message_str)
    else:
        return session_continuation_message(session, user_message_str)


def session_termination_message(session, message_text):
    time.sleep(5.5)
    # make response + ending question

    return ChatMessage.objects.create(
        session=session,
        sender='chatbot',
        message_text="Do you want to end the chat?",
        is_termination_candidate=True
    )

def session_continuation_message(session, user_message_str):

    response_message_str = "Setting and achieving goals can feel like an exciting journey, but it can also be overwhelming at times. Let’s start by breaking things down: what’s one goal that feels meaningful to you right now? Whether it’s related to your career, personal growth, or health, defining a clear and specific goal is the first step. From there, we can identify small, actionable steps to make the process more manageable. Remember, it’s not about perfection—it’s about consistent progress. If you’ve encountered obstacles, that’s okay. Challenges are a natural part of growth, and together, we can explore strategies to overcome them. Whether it’s finding motivation, staying focused, or navigating setbacks, I’m here to support you. Every step forward, no matter how small, brings you closer to where you want to be. Let’s work together to make your goals a reality!"

    start_time = time.perf_counter()
    for _ in range(150):
        time.sleep(0.01)
    end_time = time.perf_counter()
    elapsed_time = end_time - start_time
    # if it takes less than 5.5 seconds to generate the response, wait for the remaining time. 
    # Else (if it makes longer than 5.5) return the response right away.
    if elapsed_time < 5.5:
        time.sleep(5.5-elapsed_time)

    # Store chatbot response
    return ChatMessage.objects.create(
        session=session,
        sender='chatbot',
        message_text=response_message_str
    )

def get_or_create_initial_message(conversation, session):
    """
    Determines and ensures the existence of an initial chat message for a session.
    """
    # Determine the number of prior sessions (excluding current)
    prior_sessions = conversation.session_set.exclude(pk=session.pk).count()

    # Determine the initial message to start the sesion
    if prior_sessions == 0:
        # initial_message = "Hello, this is the beginning of the new conversation."
        initial_message = f"Hello! Welcome to a new session under the conversation topic '{conversation.topic}' I’m here to support you—how are you feeling today?"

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

def is_positive_response(response):
    keywords = ['yes', 'ok', 'fine', 'end']
    response = response.lower()
    return any(response.startswith(kw) for kw in keywords)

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
        
        # # Assuming AJAX POST request with JSON data
        try:
            #Converts the incoming JSON string into a dictionary.
            data = json.loads(request.body)
            user_message_str = data.get('message', '').strip()

            # 0) check if the message is empty string
            if user_message_str:

                # 1) Store user message
                user_message_obj = ChatMessage.objects.create(
                    session=session,
                    sender='user',
                    message_text=user_message_str
                )
                # 2) check if this is a termination message
                chatbot_message_list = list(session.chatmessage_set.exclude(sender='user').order_by('timestamp'))
                if ((chatbot_message_list[-1].is_termination_candidate == True) and
                    (is_positive_response(user_message_str))):
                    return JsonResponse({
                        'message': user_message_obj.message_text,
                        'response': """Thank you for sharing your thoughts with me today. 
                                    Our session is coming to a close, and I truly appreciate 
                                    your time and openness. To help us improve and better 
                                    support you, we’ll now move to a short post-session page 
                                    where you can share your feedback. Your insights are invaluable. 
                                    Let’s take this next step together.""",
                        'finish_session': True
                        })
                # 3) If not reached the termination point, generate a response
                chatbot_message_obj = process_chat_response(
                    session, user_message_str, 
                    chatbot_message_list
                    )

                return JsonResponse({
                    'message': user_message_obj.message_text,
                    'response': chatbot_message_obj.message_text,
                    'finish_session': False
                })
            # 4) If the message is empty string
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