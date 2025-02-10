from django.shortcuts import render, get_object_or_404
from interactionapp.models import Session, Conversation
from .models import SessionAnalysis
from .utils import compute_aggregate_stats, create_or_update_session_analysis, get_conversation_analysis_data
from django.db import models



def safe_div(num, denom):
    if denom == 0:
        return 0.0
    # Return a % value
    return round((num / denom) * 100.0, 3)

def build_table_data(session_analysis, 
                     fields, 
                     conv_stats,
                     user_stats, 
                     global_stats):
    """
    Builds a list of dictionaries containing statistical data 
    for emotions, topics, or pronouns.

    Args:
        session_analysis: The current session's analysis object.
        fields: A list of tuples (display_key, field_name) for the data category.
        conv_stats: Aggregated conversation-level statistics.
        user_stats: Aggregated user-level statistics.
        global_stats: Aggregated global statistics.

    Returns:
        A list of dictionaries containing comparison data, e.g.:
        [
          {
            "key": "ANGER",
            "current_val": 10,
            "current_pct": 4.0, 
            "convo_val": 2.5,
            "user_val": 3.0,
            "global_val": 2.0,
          },
          ...
        ]
    """
    # Weighted denominators for conversation, user, and global
    conv_tw = conv_stats.get('total_words', 0.0)
    user_tw = user_stats.get('total_words', 0.0)
    global_tw = global_stats.get('total_words', 0.0)
    session_tw = float(session_analysis.total_words or 1.0)  # avoid division by zero

    data_list = []
    for display_key, field_name in fields:
        current_count = getattr(session_analysis, field_name, 0)
        data_list.append({
            "key":         display_key,
            "current_val": current_count,
            "current_pct": safe_div(current_count, session_tw),
            "convo_val":   safe_div(conv_stats.get(field_name, 0.0), conv_tw),
            "user_val":    safe_div(user_stats.get(field_name, 0.0), user_tw),
            "global_val":  safe_div(global_stats.get(field_name, 0.0), global_tw),
        })
    return data_list

def session_summary(request, session_pk):
    """
    Generates a summary for a single session, including aggregated data 
    (conversation/user/global) for newly added fields like score_self_reflection.
    """
    # 1) Load the session
    session_obj = get_object_or_404(Session, pk=session_pk)
    
    # 2) Create or update session analysis
    session_analysis = create_or_update_session_analysis(session_obj)
    
    # 3) Build comparison groups
    conversation_sessions = Session.objects.filter(
        conversation=session_obj.conversation
    ).exclude(pk=session_obj.pk)
    conv_analysis_qs = SessionAnalysis.objects.filter(session__in=conversation_sessions)
    
    user_sessions = Session.objects.filter(
        conversation__user=session_obj.conversation.user
    ).exclude(pk=session_obj.pk)
    user_analysis_qs = SessionAnalysis.objects.filter(session__in=user_sessions)
    
    global_analysis_qs = SessionAnalysis.objects.all().order_by('-created_at')[:20]
    
    # 4) Compute aggregates
    conv_stats = compute_aggregate_stats(conv_analysis_qs)
    user_stats = compute_aggregate_stats(user_analysis_qs)
    global_stats = compute_aggregate_stats(global_analysis_qs)
    
    # A) Build the dictionaries for Chart.js code
    all_fields = {
        field.name for field in session_analysis._meta.get_fields()
        if isinstance(field, models.PositiveIntegerField)
    }
    emos = {
        field.name.split("_", 1)[1].upper(): getattr(session_analysis, field.name)
        for field in session_analysis._meta.get_fields() 
        if field.name.startswith('emo')
    }
    topics = {
        field.name.split("_", 1)[1].upper(): getattr(session_analysis, field.name)
        for field in session_analysis._meta.get_fields() 
        if field.name.startswith('topic')
    }
    pronouns = {
        field.name.split("_", 1)[1].upper(): getattr(session_analysis, field.name)
        for field in session_analysis._meta.get_fields() 
        if field.name.startswith('pron')
    }
    questions_and_reflections = {
        field.name.upper(): getattr(session_analysis, field.name)
        for field in session_analysis._meta.get_fields() 
        if ((field.name.startswith('pre')) or (field.name.startswith('post')) or (field.name.startswith('score')))
    }
    misc_data = {
        "total_words":    session_analysis.total_words,
        "total_messages": session_analysis.total_messages,
    }
    
    # B) Table data
    emo_fields = [(f.split('_',1)[1].upper(), f) for f in all_fields if f.startswith('emo')]
    topic_fields = [(f.split('_',1)[1].upper(), f) for f in all_fields if f.startswith('topic')]
    pronoun_fields = [(f.split('_',1)[1].upper(), f) for f in all_fields if f.startswith('pron')]
    q_r_fields = [(f.upper(), f.lower()) for f in set(questions_and_reflections.keys())]
    
    emo_data = build_table_data(session_analysis, emo_fields, conv_stats, user_stats, global_stats)
    topic_data = build_table_data(session_analysis, topic_fields, conv_stats, user_stats, global_stats)
    pronoun_data = build_table_data(session_analysis, pronoun_fields, conv_stats, user_stats, global_stats)
    q_r_data = [
        {"key":         display_key,
         "current_val": questions_and_reflections.get(display_key,1),
         "convo_val":   conv_stats.get(field_name, 0.0),
         "user_val":    user_stats.get(field_name, 0.0),
         "global_val":  global_stats.get(field_name, 0.0),}
        for display_key, field_name in q_r_fields
    ]
    
    # C) Nested dict for Chart.js
    current_analysis_dict = {
        "emos":     emos,
        "topics":   topics,
        "pronouns": pronouns,
        "misc_data": misc_data,
        "questions_and_reflections": questions_and_reflections,
    }
    context = {
        "current_session":      session_obj,
        "current_analysis":     current_analysis_dict,  # For Chart.js
        "conversation_aggregate": conv_stats,
        "user_aggregate":         user_stats,
        "global_aggregate":       global_stats,
    
        # For the comparison table:
        "emo_data":     emo_data,
        "topic_data":   topic_data,
        "pronoun_data": pronoun_data,
        "q_r_data":     q_r_data, #for question and reflection score
    }
    return render(request, "summaryapp/session_summary.html", context)


def conversation_summary(request, conversation_pk):
    """
    Renders a conversation-level summary page that shows:
     - Emotional trends over sessions (line charts)
     - Topic usage trends (grouped-bar)
     - Pronoun usage trends (grouped-bar)
    """
    # 1) Verify the conversation exists
    conversation_obj = get_object_or_404(Conversation, id=conversation_pk)

    # 2) Gather the conversation-level data from utils
    analysis_results = get_conversation_analysis_data(conversation_pk)

    # 3) Build the context
    context = {
        "conversation": conversation_obj,
        "sessions_data": analysis_results["sessions_data"],   # For iteration in the template
        "emotions_keys": analysis_results["emotions_keys"],
        "topics_keys": analysis_results["topics_keys"],
        "pronouns_keys": analysis_results["pronouns_keys"],
        "questions_keys": analysis_results["questions_keys"],
        "misc_keys": analysis_results["misc_keys"],
    }

    # 4) Render the conversation_summary template (to be built)
    return render(request, "summaryapp/conversation_summary.html", context)