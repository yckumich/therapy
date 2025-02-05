from collections import defaultdict
from interactionapp.models import ChatMessage
from .models import SessionAnalysis
from . import liwc 
from django.db import models


def create_or_update_session_analysis(session):
    """
    For the given Session, read all user messages, run LIWC analysis, 
    and store the results in SessionAnalysis. If it already exists, update it.
    """
    
    # 1) Initialize accumulators, ex)
    # {'emo_anger': 0, 'emo_anx': 0, 'emo_sad': 0, 'emo_posemo': 0, 
    #  'emo_negemo': 0, 'emo_joy': 0, 'emo_fear': 0, 'topic_work': 0, 
    #  ...}

    count_agg = {field.name: 0 for field in SessionAnalysis._meta.get_fields() 
                 if isinstance(field, models.PositiveIntegerField)}
    
    # 2) Get user messages for the session
    user_msgs = ChatMessage.objects.filter(session=session, sender="user").order_by("timestamp")
    for msg in user_msgs:
        # Use liwc.get_values to get (tokens, emos, topics, pronouns)
        tokens, emos, topics, pronouns = liwc.get_values(msg.message_text)
        
        # Accumulate emotion counts
        for e in emos:
            count_agg["emo_"+e.lower()] += emos.get(e, 0)
    
        # Accumulate topic counts
        for t in topics:
            count_agg["topic_"+t.lower()] += topics.get(t, 0)
    
       # Accumulate topic counts
        for p in pronouns:
            count_agg["pron_"+p.lower()] += pronouns.get(p, 0)

        # Misc accumulations
        count_agg['total_words'] += len(tokens)
        count_agg['total_messages']  += 1

    # 3) Merge in the pre-/post-session questionnaire data from the Session model.
    count_agg["pre_life_satisfaction"] = session.q_pre_life_satisfaction or 0
    count_agg["pre_stress_level"] = session.q_pre_stress_level or 0
    count_agg["post_sess_personal"] = session.q_pos_sess_personal or 0
    count_agg["post_sess_meaning"] = session.q_pos_sess_meaning or 0
    count_agg["post_stress_level"] = session.q_pos_stress_level or 0

    # 4) Compute a basic self-reflection score, 
    total_words = count_agg["total_words"]
    if total_words > 0:
        i_we_count = count_agg["pron_i"] + count_agg["pron_we"]
        ratio = i_we_count / float(total_words)
        # Scale it up, e.g. * 10 as a naive measure of "self reflection."
        self_reflection_score = round(ratio * 10, 2)
    else:
        self_reflection_score = 0.0

    # 5) Create or update the SessionAnalysis object
    analysis_obj, _ = SessionAnalysis.objects.update_or_create(
        session=session,
        defaults={
            **count_agg,
            "score_self_reflection": self_reflection_score,
        },
    )

    return analysis_obj


def compute_aggregate_stats(analysis_qs):
    """
    Given a QuerySet of SessionAnalysis objects, compute average or total 
    for each category, returning a dictionary.
    
    Ex: across user’s sessions or conversation’s sessions or global sessions.

    Returns a dict like:
    {
      'emo_anger': 2.3,
      'emo_anx': 0.5,
      'score_self_reflection': 3.7,
      'pre_life_satisfaction': 5.2,
      ...
    }
    """
    session_count = analysis_qs.count()

    # We want to get ALL numeric fields: both PositiveIntegerField and FloatField.
    # We'll gather from the model definition:
    numeric_fields = []
    for field in SessionAnalysis._meta.get_fields():
        if isinstance(field, (models.PositiveIntegerField, models.FloatField)):
            numeric_fields.append(field.name)

    # Initialize aggregator
    count_agg = {field_name: 0.0 for field_name in numeric_fields}

    if session_count == 0:
        # Return zeros for all numeric fields
        return count_agg

    # Sum them up across each SessionAnalysis obj
    for obj in analysis_qs:
        for field_name in numeric_fields:
            count_agg[field_name] += getattr(obj, field_name, 0.0)

    # Now we convert them to averages (except for total_words if you want it to remain sum, 
    # but let's keep them consistent and do everything as average).
    avg_dict = {}
    for k, total_val in count_agg.items():
        avg_dict[k] = round(total_val / session_count, 3)

    return avg_dict

