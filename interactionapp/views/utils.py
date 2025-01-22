import os
from django.conf import settings
from datetime import datetime
import openai
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import SystemMessage, HumanMessage

def get_session_history_as_text(session):
    """
    Return the full chat history for the specified session in a clean string form.

    FORMAT INSTRUCTIONS FOR DOWNSTREAM TASKS:
    - Each line contains a single chat message.
    - Line format:  <TIMESTAMP> - <SENDER>: <MESSAGE_TEXT>
    - Timestamps are in YYYY-MM-DD HH:MM:SS (24-hour) format.
    - Sender is either 'User' or 'Chatbot' (capitalized).
    - Example:
        2025-01-01 09:15:30 - Chatbot: Hello there! How can I help you?
        2025-01-01 09:16:10 - User: I have been feeling anxious lately.
    """
    # Retrieve all messages for this session, oldest first
    chat_messages = session.chatmessage_set.order_by('timestamp')

    # Prepare lines according to the instructions
    history_lines = [
        "FORMAT INSTRUCTIONS FOR DOWNSTREAM TASKS:",
        "- Each line contains a single chat message.",
        "- Line format:  <TIMESTAMP> - <SENDER>: <MESSAGE_TEXT>",
        "- Timestamps are in YYYY-MM-DD HH:MM:SS (24-hour) format.",
        "- Sender is either 'User' or 'Chatbot' (capitalized).",
        "ACTUAL CHAT:",        
    ]

    for msg in chat_messages:
        timestamp_str = msg.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        sender_str = msg.sender.capitalize()
        # Build the line according to the desired format
        line = f"{timestamp_str} - {sender_str}: {msg.message_text}"
        history_lines.append(line)

    # Combine all lines into a single string with newline separators
    return "\n".join(history_lines)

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
    # -------------------------------------------------------------------------------------
    conversation = session.conversation
    conversation_topic = conversation.topic
    conversation_description = (
        conversation.description if conversation.description else "No description provided."
    )

    # 2) Obtain the complete chat history as a formatted string
    #    from your existing utility function get_session_history_as_text.
    # -------------------------------------------------------------------------------------
    chat_history_str = get_session_history_as_text(session)

    # 3) Collect essential metadata about the current session
    # -------------------------------------------------------------------------------------
    prior_sessions_count = conversation.session_set.filter(pk__lt=session.pk).count()
    session_datetime_str = session.start_time.strftime("%Y-%m-%d %H:%M:%S") if session.start_time else "Unknown"
    duration_str = f"{session.duration} minutes" if session.duration else "Ongoing/Unknown"

    # 4) Build a system-style prompt that instructs the LLM (tells the model how to behave and what tone to adopt):
    #    - It should act as an experienced therapist specializing in <conversation_topic>.
    #    - We supply the conversation’s topic, description, and the entire session chat history.
    #    - The prompt also clarifies how the final summary should be structured.
    # -------------------------------------------------------------------------------------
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

    # 5) Create a LangChain ChatOpenAI object to interface with OpenAI’s ChatGPT-like models.
    #    We can specify the model name and any hyperparameters (like temperature).
    # -------------------------------------------------------------------------------------
    # 
    llm = ChatOpenAI(
        model_name="gpt-3.5-turbo", 
        temperature=0.7, #moderate temperature to craft empathetic and varied responses but still remain on-topic
    )

    # 6) Prepare the message sequence. Typically:
    #    - First, a SystemMessage sets the context/instructions.
    #    - Then, a HumanMessage signals the final user request ("Generate the summary").
    # -------------------------------------------------------------------------------------
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content="Generate the summary in the required format only.")
    ]

    # 7) Invoke the LLM with the prepared message sequence to get the summary.
    # -------------------------------------------------------------------------------------
    response = llm.invoke(messages)

    # 8) Extract the textual content of the response. We strip() to remove extraneous whitespace.
    # -------------------------------------------------------------------------------------
    session_summary = response.content.strip()

    # 9) Return the LLM-generated session summary. 
    # -------------------------------------------------------------------------------------
    return session_summary
