import os
from django.conf import settings
# from datetime import datetime
import time
from ..models import ChatMessage, Session
import openai
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
import inflect
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from summaryapp.liwc import get_values
from django.utils.timezone import now



## NEXT STEP: List of important questions the chatbot must ask: parent, job, etc 
## The response must ask the question to guide the user to answer these question. 
## Start with the most general question. 
## if The user seems they want to continue talking about the topic, entertain them for a bit more.
## If not, then move onto the next question until we use all the question. 
## Once the questions are all used, check to see if there is a topic that they are circling back
## If there is one, go back to that topic and have a few more turns. 

RESPONSE_THINKING_TIME = 5.5

def strip_prefix(text):
    if text.lower().startswith("chatbot:"):
        return text[len("chatbot:"):].lstrip()
    return text

def get_llm(language):
    return ChatOpenAI(
        model_name=settings.OPENAI_MODEL_NAME,
        temperature=settings.OPENAI_MODEL_TEMP, 
        )

def adjust_prompt_for_language(prompt, language):
    """
    Adjusts the prompt to specify the language context.
    """
    if ((language.lower() == "english") or language.lower().startswith('en')) :
        return prompt  # No change needed for English
    return f"""The user prefers to communicate in {language}.
    All responses should be written in {language}.\n\n{prompt}"""


#--------------------------------------------------------------------

def get_session_history_as_text(session):
    """
    Return the full chat history for the specified session in a clean string form.

    FORMAT INSTRUCTIONS FOR DOWNSTREAM TASKS:
    - Each line contains a single chat message.
    - Line format:  <TIMESTAMP> - <SENDER>: <MESSAGE_TEXT>
    - Timestamps are in YYYY-MM-DD HH:MM:SS (24-hour) format.
    - Sender is either 'User' or 'Chatbot' (capitalized).
    - Example:
        Chatbot: Hello there! How can I help you?
        User: I have been feeling anxious lately.
    """
    # Retrieve all messages for this session, oldest first
    chat_messages = session.chatmessage_set.order_by('timestamp')

    # Prepare lines according to the instructions
    history_lines = [
        "FORMAT INSTRUCTIONS:",
        "- Each line contains a single chat message.",
        "ACTUAL CHAT:",        
    ]

    for msg in chat_messages:
        # timestamp_str = msg.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        sender_str = msg.sender.capitalize()
        # Build the line according to the desired format
        line = f"{sender_str}: {msg.message_text}"
        history_lines.append(line)

    # Combine all lines into a single string with newline separators
    return "\n".join(history_lines)

#--------------------------------------------------------------------

def generate_session_summary(session):
    """
    Generate a detailed summary of the given session using an LLM.
    The final summary includes the session date/time, duration, number of previous sessions,
    and a context-rich summary of the conversation content.

    This function:
      1) Gathers the session's chat history as a string (via get_session_history_as_text).
      2) Incorporates conversation topic and description to give the LLM contextual knowledge.
      3) Utilizes OpenAI's GPT model (via LangChain) to produce a summarized text.
      4) Returns the summary in an easy-to-understand format.
    """
    openai.api_key = settings.OPENAI_API_KEY
    # Assigning that value into the process’s environment dictionary
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_ENDPOINT"] = "https://api.smith.langchain.com"
    os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
    os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT
    os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY


    # 1) Retrieve relevant conversation & session data
    conversation = session.conversation
    conversation_topic = conversation.topic
    conversation_description = (
        conversation.description if conversation.description else "No description provided."
    )

    # 2) Obtain the complete chat history as a formatted string
    #    from your existing utility function get_session_history_as_text.
    chat_history_str = get_session_history_as_text(session)

    # 3) Collect essential metadata about the current session
    prior_sessions_count = conversation.session_set.filter(pk__lt=session.pk).count()
    session_datetime_str = session.start_time.strftime("%Y-%m-%d %H:%M:%S") if session.start_time else "Unknown"
    duration_str = f"{session.duration} minutes" if session.duration else "Ongoing/Unknown"

    # 4) Build a system-style prompt that instructs the LLM (tells the model how to behave and what tone to adopt):
    #    - It should act as an experienced therapist specializing in <conversation_topic>.
    #    - We supply the conversation’s topic, description, and the entire session chat history.
    #    - The prompt also clarifies how the final summary should be structured.
    system_prompt = f"""
    You are an experienced therapist specialized in '{conversation_topic}'.

    The user is participating in a multi-session therapy conversation on this topic:
      - Topic: {conversation_topic}
      - Description: {conversation_description}

    This session took place at: {session_datetime_str}.
    The session's approximate duration is: {duration_str}.
    The total number of previous sessions in this conversation is: {prior_sessions_count}.

    Below is the full chat transcript for this session:
    ---------------------
    {chat_history_str}
    ---------------------

    Create a detailed summary of this session in the following format:

    SESSION SUMMARY
    Date and Time: <value>
    Duration: <value>
    Previous Sessions: <value>
    Detailed Summary: <value>

    The tone should be gentle, kind, and professional. 
    Summarize the session content accurately, reflecting on the user’s statements, progress, 
    and emotional well-being, without adding information not present in the transcript.
    """
    language = session.conversation.language or "English"
    system_prompt = adjust_prompt_for_language(system_prompt,language)
    llm = get_llm(language)

    # 6) Prepare the message sequence. Typically:
    #    - First, a SystemMessage sets the context/instructions.
    #    - Then, a HumanMessage signals the final user request ("Generate the summary").
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content="Generate the summary in the required format only.")
    ]

    # 7) Invoke the LLM and extract textual content.
    response = llm.invoke(messages)
    session_summary = response.content.strip()

    return session_summary

#--------------------------------------------------------------------

def get_or_create_initial_message(conversation, session):
    """
    Determines and ensures the existence of an initial chat message for a session.
    If an initial message already exists for this session, returns it.
    Otherwise, uses an LLM to generate a customized greeting, 
    then creates and returns that message.
    """

    # 1) Check if an initial ChatMessage already exists for this session.
    existing_initial = session.chatmessage_set.filter(is_initial=True).first()
    if existing_initial:
        return existing_initial.message_text

    # 2) Since no initial message exists yet, configure environment and LLM for generation.
    openai.api_key = settings.OPENAI_API_KEY
    # Enable or configure LangSmith-based tracing (optional)
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_ENDPOINT"] = "https://api.smith.langchain.com"
    os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
    os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT
    os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY

    # 3) Determine if this is the first session in the conversation or not.
    prior_sessions = conversation.session_set.filter(session_order__lt=session.session_order)
    prior_sessions_count = prior_sessions.count()
    print("*****prior_sessions_count*****:", prior_sessions_count)

    # 4) Collect data for the LLM prompt: conversation topic/description,
    #    plus prior sessions' summary notes (with date/time) if any exist.
    conversation_topic = conversation.topic or "General Topic"
    conversation_description = conversation.description or "No description provided."
    
    # If this is the first-ever session in this conversation.
    if prior_sessions_count == 0:
        
        system_prompt = f"""
        You are an experienced therapist specialized in '{conversation_topic}'.

        The user is starting their very first session on the topic:
        - Topic: {conversation_topic}
        - Description: {conversation_description}

        Please generate a gentle, kind, and professional initial greeting 
        to welcome the user to this session.
        Remember to keep the tone therapeutic and supportive.
        """
    # If we have prior sessions, so gather their summary_notes in chronological order.
    else:
        inflector = inflect.engine()
        session_summaries_str = ""
        for idx, prior_session in enumerate(prior_sessions):
            # Some sessions might have empty or null summary_notes, so handle gracefully
            note = (prior_session.summary_notes.strip() 
                    if prior_session.summary_notes 
                    else "No summary available.")
            # Format the date/time
            dt_str = (prior_session.start_time.strftime("%Y-%m-%d %H:%M:%S") 
                      if prior_session.start_time 
                      else "Unknown DateTime")
            session_summaries_str += f"\n {inflector.number_to_words(idx)} SESSION SUMMARY on {dt_str}:\n{note}\n"

        system_prompt = f"""
        You are an experienced therapist specialized in '{conversation_topic}'.

        The user is returning for another session on the topic:
        - Topic: {conversation_topic}
        - Description: {conversation_description}

        Here are the summary notes from all prior sessions in chronological order:
        {session_summaries_str}

        Based on this prior context, generate a gentle, kind, and professional 
        initial greeting to welcome the user back. 
        The tone should reflect the mood or progress indicated by previous sessions 
        and remain empathetic and supportive.
        """

    language = session.conversation.language or "English"
    system_prompt = adjust_prompt_for_language(system_prompt,language)
    llm = get_llm(language)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content="Please create the welcoming message in one paragraph.")
    ]

    # 7) Invoke the LLM to get the initial message
    response = llm.invoke(messages)
    initial_message_text = response.content.strip()
    initial_message_text = strip_prefix(initial_message_text)
    

    # 8) Create a ChatMessage in the database with is_initial=True
    new_initial = ChatMessage.objects.create(
        session=session,
        sender='chatbot',
        message_text=initial_message_text,
        is_initial=True
    )

    return new_initial.message_text

#--------------------------------------------------------------------

def offer_session_closure(session, user_message_str):
    """
    Gently checks whether the user wants to continue or end the current session,
    responding as a professional therapist. This replaces the old session_termination_message
    function.
    """

    # 0) Simulate or enforce a delay to mimic 'thinking time'
    start_time = time.perf_counter()

    # 1) OpenAI API Key & optional LangSmith
    openai.api_key = settings.OPENAI_API_KEY
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_ENDPOINT"] = "https://api.smith.langchain.com"
    os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
    os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT
    os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY

    chat_history_str = get_session_history_as_text(session)

    # 3) Build the system prompt referencing the user's last message
    system_prompt = f"""
        You are an experienced therapist having a conversation with a user.
        
        This therapy session has covered the following discussion so far:
        -----------------------------
        {chat_history_str}
        -----------------------------
        
        The user’s most recent statement:
        '{user_message_str}'
        
        Please respond with empathy, acknowledging their statement.
        Then gently ask if they would like to continue exploring this topic 
        or if they prefer to end the session now. 
        Keep the tone kind, professional, and supportive.
        """

    language = session.conversation.language or "English"
    system_prompt = adjust_prompt_for_language(system_prompt,language)
    llm = get_llm(language)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(
            content="""Generate a response that balances empathy and a closure prompt. 
                Acknowledge the user's most recent input and show compassion, while subtly encouraging 
                the user to make a definitive choice about ending or continuing the chat. 

                At the end of your message, guide the user to respond with a clear and definitive phrase 
                such as 'Yes' or 'No.' Gently express the importance of clarity 
                in their response to ensure smooth communication."""
        ),

    ]

    response = llm.invoke(messages)
    termination_text = response.content.strip()
    termination_text = strip_prefix(termination_text)

    end_time = time.perf_counter()
    elapsed_time = end_time - start_time

    if end_time - start_time < RESPONSE_THINKING_TIME:
        time.sleep(RESPONSE_THINKING_TIME - elapsed_time)

    # 4) Create and return the new ChatMessage
    return ChatMessage.objects.create(
        session=session,
        sender='chatbot',
        message_text=termination_text,
        is_end_session_prompt=True,
        question_ref=None,
    )

#--------------------------------------------------------------------

class SessionEndDecision(BaseModel):
    end_session: bool = Field(..., description="True if user wants to end, False if user wants to continue.")

def determine_session_end(session: Session, chatbot_question:str, user_input: str) -> bool:
    """
    Uses an LLM to parse the user's response regarding session closure.
    Returns True if the user wants to end the session, otherwise False.
    """

    openai.api_key = settings.OPENAI_API_KEY
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_ENDPOINT"] = "https://api.smith.langchain.com"
    os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
    os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT
    os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY

    print("user_input:", user_input)
    user_input = user_input or "No"

    # Prompt instructing the model to output a JSON with end_session = true or false
    system_prompt = f"""
    You are to classify the user's text as 'end_session: true' if they want to end, 
    or 'end_session: false' if they want to continue.

    Below shows the actual messages between the Chatbot and User.

    Question Asked by Chatbot:'{chatbot_question.strip()}'

    User's response: '{user_input.strip()}'
    
    Output must be valid JSON with the structure(This part must be in English):
    {{
        "end_session": <boolean>
    }}
    
    Do not include any other keys or text.
    """

    language = session.conversation.language or "English"
    system_prompt = adjust_prompt_for_language(system_prompt, language)
    llm = get_llm(language)

    prompt = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Return valid JSON only.")
    ]

    response = llm.invoke(prompt)
    raw_json = response.content.strip()

    # pydantic parse
    try:
        decision = SessionEndDecision.model_validate_json(raw_json)
        print("*****decision*****: ", decision.end_session,"---",type(decision.end_session))
        return decision.end_session
    except Exception:
        # If parsing fails, assume user doesn't want to end session
        # or fallback to old approach
        return False
    
#--------------------------------------------------------------------

def generate_session_closing_message_obj(session):
    """
    Creates a final parting message once the user decides to end the session.
    It references the current session's chat logs and 
    the last session's summary_notes to incorporate any shift in sentiment or key themes.
    """
    start_time = time.perf_counter()

    openai.api_key = settings.OPENAI_API_KEY
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_ENDPOINT"] = "https://api.smith.langchain.com"
    os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
    os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT
    os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY

    conversation = session.conversation

    # 1) Retrieve the last session (if any) before the current one for summary_notes
    prior_sessions = conversation.session_set.filter(pk__lt=session.pk).order_by('-start_time')
    last_session_summary = None
    if prior_sessions.exists():
        last_session_summary = prior_sessions.first().summary_notes or ""

    # 2) Build short chat history string for the *current* session 
    #    (or any other context you need for the final message).
    current_history = get_session_history_as_text(session)

    # 3) Build the prompt
    system_prompt = f"""
        You are an experienced therapist. 
        The user is ending this session. 
        Please provide a final parting note that:
        - Briefly reflects any progress or themes 
            from the user's conversation today (see 'current_history' below).
        - References any important changes or improvements from their last session 
            (if 'last_session_summary' is provided).
        - Encourages them to return if they need further support.
        - Maintains a gentle, kind, and professional tone.

        Last Session Summary (if any):
        {last_session_summary}

        Current Session Chat History:
        {current_history}

        Generate a short message (one to two paragraphs). 
        """

    language = session.conversation.language or "English"
    system_prompt = adjust_prompt_for_language(system_prompt,language)
    llm = get_llm(language)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content="Produce a final farewell message for the user.")
    ]
    response = llm.invoke(messages)
    closing_text = response.content.strip()

    _ = ChatMessage.objects.create(
                        session=session,
                        sender='chatbot',
                        message_text=closing_text,
                        is_final=True,
                    )
    end_time = time.perf_counter()
    elapsed_time = end_time - start_time

    if end_time - start_time < RESPONSE_THINKING_TIME:
        time.sleep(RESPONSE_THINKING_TIME - elapsed_time)

    return closing_text

#--------------------------------------------------------------------

def generate_contextual_response(session, 
                                 user_message_str,
                                 question_obj=None, 
                                 is_short_response=False):
    
    """
    Generates a context-aware, therapeutic chatbot response for the ongoing session.
    1) Collects all previous session summaries in the current conversation.
    2) Collects the current session's chat history (highest priority context).
    3) Builds an LLM prompt instructing the model to behave as a professional therapist,
       retaining empathetic and supportive tone.
    4) Produces a ChatMessage object with the LLM’s response, simulating a minimum 
       thinking time of RESPONSE_THINKING_TIME (5.5s).
       
    Parameters:
        - session: Session instance.
        - user_message_str: the user's most recent input.
        - question_obj: SessionQuestion object used to guide this response (optional).
        - is_short_response: True if the response is a brief bridge rather than question-based.

    Returns:
        - ChatMessage instance (already saved).
    """

    start_time = time.perf_counter()

    # === OpenAI + LangSmith Environment Setup ===
    os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_ENDPOINT"] = "https://api.smith.langchain.com"
    os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
    os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT

    # === Context ===
    conversation = session.conversation
    conversation_topic = conversation.topic or "General Topic"

    # Gather prior session summaries
    prior_sessions_qs = conversation.session_set.filter(pk__lt=session.pk).order_by('start_time')
    all_summaries_str = ""
    for idx, prior_sess in enumerate(prior_sessions_qs, start=1):
        summary_note = prior_sess.summary_notes.strip() if prior_sess.summary_notes else "No summary available."
        sess_start_time_str = (prior_sess.start_time.strftime("%Y-%m-%d %H:%M:%S")
                               if prior_sess.start_time
                               else "Unknown DateTime")
        all_summaries_str += f"\nSession #{idx} ({sess_start_time_str}) Summary:\n{summary_note}\n"

    # Get chat history
    current_session_history = get_session_history_as_text(session)

    # === Build PROMPT ===
    if is_short_response:
        system_prompt = f"""
            You are a compassionate therapist engaged in a therapy session on the topic of '{conversation_topic}'.
            
            Here is context from prior sessions:
            -------------------------
            {all_summaries_str if all_summaries_str else "No prior session summaries."}
            -------------------------
            
            Here is the current chat log:
            -------------------------
            {current_session_history}
            -------------------------
            
            The user just sent this message:
            "{user_message_str}"
            
            Please generate a **very short response** (1–2 sentences) that:
            - Acknowledges the user's input.
            - Feels natural and emotionally supportive.
            - **Does not introduce new content or ideas.**
            - Encourages the user to expand gently, using one of the following examples:
            
            Examples:
            - "Say a little more..."
            - "Tell me more."
            - "This is helpful. How do you feel now as you talk about this?"
            - "Don’t stop. Say more..."
            - "Anything you would like to add?"
            - "Following up to that, where will you go from here?"
            
            Choose one based on the tone of the user's message.
        """
    else:
        question_str = f"The guiding question is:\n\t'{question_obj.question_text}'" if question_obj else ""
        system_prompt = f"""
            You are an experienced therapist specialized in '{conversation_topic}'.
            
            Here is context from previous sessions:
            -------------------------
            {all_summaries_str if all_summaries_str else "No prior session summaries."}
            -------------------------
            
            Current session history:
            -------------------------
            {current_session_history}
            -------------------------
            
            The user's latest message is:
            "{user_message_str}"
            
            {question_str}
            
            Please generate a thoughtful, empathetic, and professional response that:
            - Responds directly to the user's message.
            - Builds on the guiding question if provided.
            - Uses warm and gentle tone.
            - Ends with a thoughtful open-ended question to continue the discussion.
        """

    # === Final LLM setup ===
    language = conversation.language or "English"
    system_prompt = adjust_prompt_for_language(system_prompt, language)
    llm = get_llm(language)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content="Please write the appropriate response.")
    ]

    response = llm.invoke(messages)
    response_text = response.content.strip()
    response_text = strip_prefix(response_text)  # Add this line

    # Enforce minimum response delay
    elapsed_time = time.perf_counter() - start_time
    
    if elapsed_time < RESPONSE_THINKING_TIME:
        time.sleep(RESPONSE_THINKING_TIME - elapsed_time)

    return ChatMessage.objects.create(
        session=session,
        sender="chatbot",
        message_text=response_text,
        question_ref=None if is_short_response else question_obj
    )




# ================== Rule-Base Logic ==================
def get_dominant(item_dict):
    """
    Returns the dominant item in the dictionary based on:
    - Top item's value is > 1
    - Top item occurs at least 1.5x more than the second
    - Input: dictionary of items with counts
    - Output: dominant subject if any or None
    """

    sorted_items = sorted(item_dict.items(), key=lambda x: x[1], reverse=True)
    if len(sorted_items) < 2:
        return sorted_items[0][0] if sorted_items and sorted_items[0][1] > 1 else None
    top, second = sorted_items[0], sorted_items[1]

    return top[0] if top[1] > 1 and top[1] > second[1] * 1.5 else None



def get_sorted_unasked(session, ref_type):
    return session.sessionquestion_set.filter(
        reflection_type=ref_type, is_asked=False
    ).order_by('question_order', 'depth')

def determine_next_question(session, 
                            user_input: str, 
                            last_question_meta: dict):
    """
    Determines the next question to ask in the therapy session.

    Parameters:
    - session: Django Session model instance
    - user_input: latest message from the user
    - last_question_meta: {
        "question_id": Optional[int],
        "reflection_type": Optional[str],
        "source": str ("INTRO" or "QUESTION")
      }

    Returns:
    dict:
    {
        "end_conversation": bool,
        "short_response": bool,
        "question": SessionQuestion or None
    }
    """

    # 0. End if session has exceeded planned duration

    elapsed_minutes = (now() - session.start_time).total_seconds() / 60 if session.start_time else 0
    # 1a. If no more questions and time is still left (extended session)
    if (
        elapsed_minutes < session.current_allowed_duration and
        not session.sessionquestion_set.filter(is_asked=False).exists()
    ):
        return {
            "end_conversation": False,
            "short_response": True,
            "question": None
        }
    
    # 1b. If no more questions and even extended time is up
    if (
        elapsed_minutes >= session.current_allowed_duration and
        not session.sessionquestion_set.filter(is_asked=False).exists()
    ):
        return {
            "end_conversation": True,
            "short_response": False,
            "question": None
        }


    # 2. Analyze user input
    _, emos, topics, pronouns = get_values(user_input)
    dominant_emo = get_dominant(emos)
    dominant_topic = get_dominant(topics)

    # 3. Reflection check
    last_reflection_type = last_question_meta.get("reflection_type", "")
    was_reflection = last_reflection_type in ["Topic", "Emotion", "Pronoun", "Generic"]

    # === Decision Logic ===

    # a. Short response check (length-based for now)
    if (len(user_input.strip()) < 100 
        and last_question_meta.get("source") != "INTRO" 
        and not was_reflection):
        return {"end_conversation": False,
                "short_response": True, 
                "question": None}

    # b. Topic Reflection
    if dominant_topic and not was_reflection:
        topic_qs = get_sorted_unasked(session, "Topic")
        if topic_qs.exists():
            q = topic_qs.first()
            q.is_asked = True
            q.save()
            return {"end_conversation": False, 
                    "short_response": False, 
                    "question": q}

    # c. Emotion Reflection
    if dominant_emo and not was_reflection:
        emo_qs = get_sorted_unasked(session, "Emotion")
        if emo_qs.exists():
            q = emo_qs.first()
            q.is_asked = True
            q.save()
            return {"end_conversation": False, 
                    "short_response": False, 
                    "question": q}

    # d. Pronoun Reflection
    ipron = pronouns.get("IPRON", 0)
    shehe = pronouns.get("SHEHE", 0)
    i_pron = pronouns.get("I", 0)
    if (ipron + shehe > i_pron) and not was_reflection:
        pronoun_qs = get_sorted_unasked(session, "Pronoun")
        if pronoun_qs.exists():
            q = pronoun_qs.first()
            q.is_asked = True
            q.save()
            return {"end_conversation": False, 
                    "short_response": False,
                    "question": q}

    # e. Generic Reflection
    if not was_reflection:
        generic_qs = get_sorted_unasked(session, "Generic")
        if generic_qs.exists():
            q = generic_qs.first()
            q.is_asked = True
            q.save()
            return {"end_conversation": False,
                    "short_response": False, 
                    "question": q}

    # f. Main Question
    main_qs = get_sorted_unasked(session, "Main")
    if main_qs.exists():
        q = main_qs.first()
        q.is_asked = True
        q.save()
        return {"end_conversation": False,
                "short_response": False,
                "question": q}

    # g. Fallback: Any unasked question
    fallback_qs = session.sessionquestion_set.filter(is_asked=False).order_by("question_order","depth")
    if fallback_qs.exists():
        q = fallback_qs.first()
        q.is_asked = True
        q.save()
        return {"end_conversation": False,
                "short_response": False,
                "question": q}

    # No questions found — end the conversation
    return {"end_conversation": True,
            "short_response": False,
            "question": None}




