from django.shortcuts import render, get_object_or_404, redirect
from ..models import (Conversation, 
                      Session,
                      ConversationTemplate, 
                      SessionTemplate, 
                      QuestionTemplate,)
from django.views.generic import TemplateView
from django.urls import reverse
from django.utils import timezone
from .utils import generate_session_summary
from summaryapp.utils import create_or_update_session_analysis
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.db import transaction
from collections import defaultdict
from urllib.parse import urlparse



# ---------SESSIONS VIEWS---------
class SessionStartView(TemplateView):
    template_name = 'interactionapp/session_start.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Retrieve conversation_id,session_id from GET parameters
        conversation_id = self.request.GET.get('conversation_id')
        session_id = self.request.GET.get('session_id')
        context['conversation_id'] = conversation_id
        context['session_id'] = session_id 
        return context
    
    def post(self, request, *args, **kwargs):
        # Retrieve conversation_id,session_id from GET parameters
        conversation_id = request.GET.get('conversation_id')
        session_id = request.GET.get('session_id')

        if not conversation_id:
            #if converation_id is missing:
            return redirect('interactionapp:conversations')
        
        # Get the Conversation and Session object; ensure it belongs to the current user
        conversation = get_object_or_404(Conversation, pk=conversation_id, user=request.user)
        session = get_object_or_404(Session, pk=session_id, conversation=conversation)

        #If session is already started, redirect to chat
        if session.start_time:
            return redirect(reverse('interactionapp:chat', kwargs={'session_pk': session.pk}))

        # Get survey responses
        life_satisfaction = request.POST.get('life_satisfaction')
        stress_level = request.POST.get('stress_level')

        #render the same page with warning sign
        if not (life_satisfaction and stress_level):
            context = self.get_context_data()
            context['error'] =  "Please answer all questions."
            return self.render_to_response(context)
        
        # Update the existing session
        session.q_pre_life_satisfaction = int(life_satisfaction)
        session.q_pre_stress_level = int(stress_level)
        session.start_time = timezone.now()
        session.is_active = True
        session.save()

        # Redirect to chat
        return redirect(reverse('interactionapp:chat', kwargs={'session_pk': session.pk}))


class SessionEndView(TemplateView):
    template_name = 'interactionapp/session_end.html'

    def get_context_data(self, **kwargs):
        """
        For GET requests, retrieve the session using the session_id
        passed as a query parameter and include it in the context.
        """
        context = super().get_context_data(**kwargs)
        session_id = self.request.GET.get('session_id')
        if session_id:
            # Ensure that the session belongs to the current user.
            context['session'] = get_object_or_404(Session, pk=session_id, conversation__user=self.request.user)
        else:
            context['session'] = None
        return context

    def post(self, request, *args, **kwargs):
        """
        For POST requests, retrieve the survey responses and store them in the existing Session.
        Then, mark the session as ended (update `end_time` and `is_active`) and redirect to the conversation list.
        """
        session_id = self.request.GET.get('session_id')
        if not session_id:
            return redirect(reverse('interactionapp:conversations'))

        # Retrieve the session for the current user.
        session = get_object_or_404(Session, pk=session_id, conversation__user=request.user)

        # Get survey responses.
        post_sess_personal = request.POST.get('post_sess_personal')
        post_sess_meaning = request.POST.get('post_sess_meaning')
        post_stress_level = request.POST.get('post_stress_level')

        # Validate responses.
        if not (post_sess_personal and post_sess_meaning and post_stress_level):
            context = self.get_context_data()
            context['error'] = "Please answer all questions."
            return self.render_to_response(context)

        # Save the survey responses in the Session and create SessionAnalysis object
        session.q_pos_sess_personal = post_sess_personal
        session.q_pos_sess_meaning = post_sess_meaning
        session.q_pos_stress_level = post_stress_level
        session.summary_notes = generate_session_summary(session)
        session.end_time = timezone.now()
        session.is_active = False  # Mark the session as ended.
        session.save()
        create_or_update_session_analysis(session=session)


        # Redirect the user back to the conversation list view.
        return redirect(f"{reverse('interactionapp:conversations')}?selected={session.conversation.pk}")


@staff_member_required
def session_template_builder(request, template_id):
    """
    Allows staff (SMEs) to see existing SessionTemplates for a given 
    ConversationTemplate and create new ones with associated QuestionTemplates.
    """

    conversation_tmpl = get_object_or_404(ConversationTemplate, pk=template_id)
    
    # Get existing SessionTemplates for display in a table
    session_templates = SessionTemplate.objects.filter(
        conversation_template=conversation_tmpl
    ).order_by('session_order')

    if request.method == 'POST':
        # The user clicked "Add Session" from the modal

        planned_duration_raw = request.POST.get('planned_duration')
        planned_duration = int(planned_duration_raw) if planned_duration_raw else 20
        session_notes = request.POST.get('session_notes', '')
        session_order = int(request.POST.get('session_order', '1'))

        # 1. Create the SessionTemplate
        new_session = SessionTemplate.objects.create(
            conversation_template=conversation_tmpl,
            planned_duration=planned_duration,
            session_notes=session_notes,
            session_order=session_order
        )

        # 2. Parse questions from the POST
        # Eexpect them to be arrays: reflection_topic[], depth[], question_text[], question_order[]
        reflection_types = request.POST.getlist('reflection_type[]')
        reflection_themes = request.POST.getlist('reflection_theme[]')
        depths = request.POST.getlist('depth[]')
        question_texts = request.POST.getlist('question_text[]')
        question_orders = request.POST.getlist('question_order[]')

        # Create QuestionTemplate objects
        for i in range(len(reflection_types)):
            type_val = reflection_types[i].strip()
            theme_val = reflection_themes[i].strip()
            depth_val = int(depths[i].strip()) if depths[i] else 0
            q_text_val = question_texts[i].strip()
            q_order_val = int(question_orders[i].strip()) if question_orders[i] else 0

            QuestionTemplate.objects.create(
                session_template=new_session,
                reflection_type = type_val,
                reflection_theme = theme_val,
                depth=depth_val,
                question_text=q_text_val,
                question_order=q_order_val
            )
        messages.success(request, "Session Template created successfully!")
        return redirect('interactionapp:session-template-builder', template_id=template_id)
    
    else:
        # If GET, just render the page showing existing sessions
        context = {
            'conversation_tmpl': conversation_tmpl,
            'session_templates': session_templates
        }
        return render(request, 'interactionapp/session_template_builder.html', context)
    

@staff_member_required
def edit_session_template(request, session_id):
    session = get_object_or_404(SessionTemplate, pk=session_id)
    conversation = session.conversation_template

    if request.method == 'POST':
        session.planned_duration = int(request.POST.get('planned_duration', 20))
        session.session_notes = request.POST.get('session_notes', '')
        session.session_order = int(request.POST.get('session_order', 1))
        session.save()

        # Delete existing questions and replace with new ones
        session.questiontemplate_set.all().delete()

        reflection_types = request.POST.getlist('reflection_type[]')
        reflection_themes = request.POST.getlist('reflection_theme[]')
        depths = request.POST.getlist('depth[]')
        question_texts = request.POST.getlist('question_text[]')
        question_orders = request.POST.getlist('question_order[]')

        for i in range(len(question_texts)):
            if not question_texts[i].strip():
                continue
            QuestionTemplate.objects.create(
                session_template=session,
                reflection_type=reflection_types[i],
                reflection_theme=reflection_themes[i],
                depth=int(depths[i]),
                question_text=question_texts[i],
                question_order=int(question_orders[i])
            )
        # ✅ Use HTTP_REFERER to redirect back to where the form came from
        referer = request.META.get('HTTP_REFERER')
        if referer:
            parsed_url = urlparse(referer)
            if 'conversation-templates' in parsed_url.path:
                return redirect(f"{reverse('interactionapp:conversation-template-list')}?selected={conversation.id}")
            elif 'session-template-builder' in parsed_url.path:
                return redirect('interactionapp:session-template-builder', template_id=conversation.id)


        messages.success(request, "Session updated successfully!")
        return redirect('interactionapp:session-template-builder', template_id=conversation.id)



@staff_member_required
@transaction.atomic
def delete_session_template(request, session_id):
    session = get_object_or_404(SessionTemplate, pk=session_id)
    conversation_id = session.conversation_template.id
    current_order = session.session_order

    # Delete the session and its questions
    session.delete()

    # Update order of remaining sessions
    remaining_sessions = SessionTemplate.objects.filter(
        conversation_template_id=conversation_id,
        session_order__gt=current_order
    ).order_by('session_order')

    for s in remaining_sessions:
        s.session_order -= 1
        s.save()

    messages.success(request, "Session removed and order updated.")
    return redirect('interactionapp:session-template-builder', template_id=conversation_id)


def get_session_structure_string(session):
    conversation = session.conversation_template
    lines = []

    # Conversation Info
    lines.append("=== Conversation ===")
    lines.append(f"Topic       : {conversation.topic}")
    lines.append(f"Description : {conversation.description or 'None'}")
    lines.append("")

    # Session Info
    lines.append("=== Session Info ===")
    lines.append(f"Session ID      : {session.id}")
    lines.append(f"Order           : {session.session_order}")
    lines.append(f"Planned Duration: {session.planned_duration} minutes")
    lines.append(f"Notes           : {session.session_notes or 'None'}")
    lines.append("")

    # Group and sort questions by (reflection_type, reflection_theme)
    questions = session.questiontemplate_set.all()
    grouped = defaultdict(list)
    for q in questions:
        group_key = (q.reflection_type, q.reflection_theme)
        grouped[group_key].append(q)

    lines.append("=== Questions Tree ===")
    for (rtype, rtheme) in sorted(grouped.keys()):
        lines.append(f"\nReflection Type: {rtype.capitalize()} | Theme: {rtheme}")
        sorted_questions = sorted(grouped[(rtype, rtheme)], key=lambda q: (q.depth, q.question_order))

        current_depth = None
        for q in sorted_questions:
            if q.depth != current_depth:
                current_depth = q.depth
                lines.append(f"  - Depth: {current_depth}")
            lines.append(f"    ({q.question_order}) {q.question_text}")

    return "\n".join(lines)
