from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse
from ..models import Session, ChatMessage
from .utils import (determine_next_question, 
                    get_or_create_initial_message, 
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

def process_chat_response(session, user_message_str):
    """
    Processes user input and determines the next chatbot response using rule-based logic.
    Stores the response and returns the ChatMessage object.
    """

    # 1. Get metadata from last chatbot message
    last_chatbot_msg = session.chatmessage_set.filter(sender='chatbot').order_by('-timestamp').first()
    last_meta = {
        "question_id": last_chatbot_msg.question_ref.id if last_chatbot_msg and last_chatbot_msg.question_ref else None,
        "reflection_type": last_chatbot_msg.question_ref.reflection_type if last_chatbot_msg and last_chatbot_msg.question_ref else None,
        "source": "INTRO" if last_chatbot_msg and last_chatbot_msg.is_initial else "QUESTION"
    }

    # 2. Determine next question or signal from rule engine
    result = determine_next_question(session, user_message_str, last_meta)

    # 3. If session should end, trigger gentle closing prompt
    if result["end_conversation"]:
        return offer_session_closure(session, user_message_str)

    # 4. Handle short response (non-question logic)
    return generate_contextual_response(
        session,                                              
        user_message_str,                                              
        question_obj=None if result["short_response"] else result.get("question"),                                               
        is_short_response=result["short_response"],
    )

def chat_session_view(request, session_pk):
    """
    Handles the main chat page (GET + POST/AJAX) for a specific session.
    """

    try:
        session = Session.objects.get(pk=session_pk)
    except Session.DoesNotExist:
        raise Http404("No Session object matches the given query. \n(interaction:views:179)")

    # Redirect if session hasn't started yet
    if not session.start_time:
        return redirect(
            reverse('interactionapp:session-start') +
            f"?conversation_id={session.conversation.id}&session_id={session.pk}"
        )
    
    conversation = session.conversation
    initial_message = get_or_create_initial_message(conversation, session)

    if request.method == 'POST':
        # Assuming AJAX POST request with JSON data
        try:
            #Converts the incoming JSON string into a dictionary.
            data = json.loads(request.body)
            user_message_str = data.get('message', '').strip()
            
            if not user_message_str:
                return JsonResponse({'error': 'Empty message'}, status=400)

            # 0) check if the message is empty string
            if user_message_str:
                # 1) Store user message
                user_message_obj = ChatMessage.objects.create(
                    session=session,
                    sender='user',
                    message_text=user_message_str
                )

                # 2. Check if last message was an end-session prompt
                last_chatbot_msg = session.chatmessage_set.filter(
                    sender='chatbot').order_by('-timestamp').first()
                if (
                    last_chatbot_msg 
                    and last_chatbot_msg.is_end_session_prompt
                    ):
                    user_wants_to_end =  determine_session_end(
                        session=last_chatbot_msg.session,
                        chatbot_question=last_chatbot_msg.message_text,
                        user_input=user_message_str
                    )
                    if user_wants_to_end:
                        closing_text = generate_session_closing_message_obj(last_chatbot_msg.session)
                        return JsonResponse({
                            'message': user_message_obj.message_text,
                            'response': closing_text,
                            'finish_session': True
                        })
                    else:
                        session.current_allowed_duration += 5
                        session.save()
                # 3. Else: Generate next chatbot message using rule engine
                chatbot_message_obj = process_chat_response(
                    session=session,
                    user_message_str=user_message_str
                )

                return JsonResponse({
                    'message': user_message_obj.message_text,
                    'response': chatbot_message_obj.message_text,
                    'finish_session': False
                })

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



