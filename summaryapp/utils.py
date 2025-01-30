from collections import defaultdict
from interactionapp.models import ChatMessage
from .models import SessionAnalysis
from . import liwc 

def create_or_update_session_analysis(session):
    """
    For the given Session, read all user messages, run LIWC analysis, 
    and store the results in SessionAnalysis. If it already exists, update it.
    """
    # 1) Initialize accumulators
    emos_agg = {"ANGER": 0, "ANX": 0, "SAD": 0, "POSEMO": 0, "NEGEMO": 0, "JOY": 0, "FEAR": 0}
    topics_agg = {"WORK": 0, "MONEY": 0, "HOME": 0, "HEALTH": 0, "FAMILY": 0, 
                  "FRIEND": 0, "POLITICAL": 0, "PURPOSE": 0, "ORDER": 0, "JUSTICE": 0}
    pronouns_agg = {'I': 0, 'WE': 0, 'OTHER': 0, 'SHEHE': 0, 'IPRON': 0}

    total_words = 0
    total_messages = 0

    # 2) Get user messages for the session
    user_msgs = ChatMessage.objects.filter(session=session, sender="user").order_by("timestamp")
    for msg in user_msgs:
        # Use liwc.get_values to get (tokens, emos, topics, pronouns)
        tokens, emos, topics, pronouns = liwc.get_values(msg.message_text)

        # Accumulate emotion counts
        for k in emos_agg:
            emos_agg[k] += emos.get(k, 0)

        # Accumulate topic counts
        for k in topics_agg:
            topics_agg[k] += topics.get(k, 0)

       # Accumulate topic counts
        for k in pronouns_agg:
            pronouns_agg[k] += pronouns.get(k, 0)

        total_words     += len(tokens)
        total_messages  += 1

    # 3) Store in SessionAnalysis (create or update)
    defaults = {
        "emos":     emos_agg,
        "topics":   topics_agg,
        "pronouns": pronouns_agg,
        "misc_data": {
            "total_words": total_words,
            "total_messages": total_messages,
            "q_pre_life_satisfaction": session.q_pre_life_satisfaction,  # example from Session model
            "q_pre_stress_level": session.q_pre_stress_level,
            "q_pos_sess_personal": session.q_pos_sess_personal,
            "q_pos_sess_meaning": session.q_pos_sess_meaning,
            "q_pos_stress_level": session.q_pos_stress_level,
        }
    }
    analysis_obj, created = SessionAnalysis.objects.update_or_create(
        session=session,
        defaults=defaults
    )
    return analysis_obj

def compute_aggregate_stats(analysis_qs):
    """
    Given a QuerySet of SessionAnalysis objects, compute average or total 
    for each category, returning a dictionary. 
    Ex: across user’s sessions or conversation’s sessions or global sessions.
    """
    agg_emos = defaultdict(int)
    agg_topics = defaultdict(int)
    agg_pronouns = defaultdict(int)
    session_count = analysis_qs.count()
    total_word_sum = 0

    if session_count == 0:
        return None  # or a default dict with zeros

    for item in analysis_qs:
        for k,v in item.emos.items():
            agg_emos[k] += v
        for k,v in item.topics.items():
            agg_topics[k] += v
        for k,v in item.pronouns.items():
            agg_pronouns[k] += v
        total_word_sum += item.misc_data.get("total_words", 0)

    # Build a final dictionary, maybe compute the average per session.
    avg_emos = {k: (agg_emos[k]*1.0 / session_count) for k in agg_emos}
    avg_topics = {k: (agg_topics[k]*1.0 / session_count) for k in agg_topics}
    avg_pronouns = {k: (agg_pronouns[k]*1.0 / session_count) for k in agg_pronouns}
    avg_words_per_session = total_word_sum*1.0 / session_count

    return {
        "emos": avg_emos,
        "topics": avg_topics,
        "pronouns": avg_pronouns,
        "avg_total_words": avg_words_per_session,
        "session_count": session_count
    }
