from django.shortcuts import render, get_object_or_404
from ..models import Session, ChatMessage
from .utils import (get_or_create_initial_message, 
                    offer_session_closure,
                    determine_session_end,
                    generate_session_closing_message_obj,
                    generate_contextual_response
                    )
from django.http import JsonResponse
from django.http import Http404
import time
import json

# ---------CHAT VIEWS---------
def process_chat_response(session, user_message_str, chatbot_message_list):
    # Placeholder function: currently returns "Ok"
    # Replace this with actual chatbot logic or OpenAI API calls in the future

    if len(chatbot_message_list) % 5 == 0:
        return offer_session_closure(session, user_message_str)
    else:
        return generate_contextual_response(session, user_message_str)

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
                chatbot_message_list = list(
                    session.chatmessage_set
                    .exclude(sender='user')
                    .order_by('timestamp')
                )
                last_message_obj = chatbot_message_list[-1]
                if ((last_message_obj.is_end_session_prompt == True) and
                    (determine_session_end(
                        session=last_message_obj.session,
                        chatbot_question=last_message_obj.message_text, 
                        user_input=user_message_str)
                    )):
                    closing_text = generate_session_closing_message_obj(last_message_obj.session)
                    return JsonResponse({
                        'message': user_message_obj.message_text,
                        'response': closing_text,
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



