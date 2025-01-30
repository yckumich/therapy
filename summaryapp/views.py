from django.shortcuts import render, get_object_or_404
from interactionapp.models import Session
from .models import SessionAnalysis
from .utils import compute_aggregate_stats, create_or_update_session_analysis

def session_summary(request, session_pk):
    """
    Generates a summary for a single session at the "session level."
    Compares the session's stats with:
     1) Other sessions in the same conversation
     2) Other sessions from this user (all conversations)
     3) Global (recent) sessions from all users
    """

    # 1) Load the session
    session_obj = get_object_or_404(Session, pk=session_pk)

    # 2) Compute or retrieve the session analysis
    session_analysis = create_or_update_session_analysis(session_obj)

    # 3) Build comparison groups
    #    (Conversation-level, User-level, Global-level)
    conversation_sessions = Session.objects.filter(
        conversation=session_obj.conversation
    ).exclude(pk=session_obj.pk)
    conv_analysis_qs = SessionAnalysis.objects.filter(session__in=conversation_sessions)

    user_sessions = Session.objects.filter(
        conversation__user=session_obj.conversation.user
    ).exclude(pk=session_obj.pk)
    user_analysis_qs = SessionAnalysis.objects.filter(session__in=user_sessions)

    global_analysis_qs = SessionAnalysis.objects.all().order_by('-created_at')[:20]

    # 4) Compute aggregates for each group
    conv_stats = compute_aggregate_stats(conv_analysis_qs)
    user_stats = compute_aggregate_stats(user_analysis_qs)
    global_stats = compute_aggregate_stats(global_analysis_qs)

    # Grab total words to avoid division by zero
    total_words = session_analysis.misc_data.get('total_words', 0)
    if total_words == 0:
        total_words = 1

    # ---------------------------
    # 1) Prepare Emotions Data
    # ---------------------------
    emo_data = []
    # session_analysis.emos is a dict like {"ANGER": 0, "ANX": 13, ...}
    # conversation_aggregate.emos is similar, etc.
    # We do lookups here so the template can just loop without bracket notation.
    for key, current_val in session_analysis.emos.items():
        convo_val = conv_stats['emos'].get(key, None) if (conv_stats and conv_stats['emos']) else None
        user_val = user_stats['emos'].get(key, None) if (user_stats and user_stats['emos']) else None
        global_val = global_stats['emos'].get(key, None) if (global_stats and global_stats['emos']) else None

        emo_data.append({
            'key': key,
            'current_val': current_val,
            'convo_val': convo_val,
            'user_val': user_val,
            'global_val': global_val,
        })

    # ---------------------------
    # 2) Prepare Topics Data
    # ---------------------------
    topic_data = []
    for key, current_val in session_analysis.topics.items():
        convo_val = conv_stats['topics'].get(key, None) if (conv_stats and conv_stats['emos']) else None
        user_val = user_stats['topics'].get(key, None) if (user_stats and user_stats['emos']) else None
        global_val = global_stats['topics'].get(key, None) if (global_stats and global_stats['emos']) else None

        topic_data.append({
            'key': key,
            'current_val': current_val,
            'convo_val': convo_val,
            'user_val': user_val,
            'global_val': global_val,
        })

    # ---------------------------
    # 3) Prepare Pronouns Data
    # ---------------------------
    pronoun_data = []
    for key, current_val in session_analysis.pronouns.items():
        convo_val = conv_stats['pronouns'].get(key, None) if (conv_stats and conv_stats['emos']) else None
        user_val = user_stats['pronouns'].get(key, None) if (user_stats and user_stats['emos']) else None
        global_val = global_stats['pronouns'].get(key, None) if (global_stats and global_stats['emos']) else None

        pronoun_data.append({
            'key': key,
            'current_val': current_val,
            'convo_val': convo_val,
            'user_val': user_val,
            'global_val': global_val,
        })

    context = {
        "current_session": session_obj,
        "current_analysis": session_analysis,
        "conversation_aggregate": conv_stats,
        "user_aggregate": user_stats,
        "global_aggregate": global_stats,
        "emo_data": emo_data,
        "topic_data": topic_data,
        "pronoun_data": pronoun_data,
    }

    return render(request, "summaryapp/session_summary.html", context)
