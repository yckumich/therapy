from django.shortcuts import get_object_or_404, redirect
from ..models import Conversation, Session
from django.views.generic import TemplateView
from django.urls import reverse
from django.utils import timezone
from .utils import generate_session_summary


# ---------SESSIONS VIEWS---------
class SessionStartView(TemplateView):
    template_name = 'interactionapp/session_start.html'

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)
        # Retrieve conversation_id from GET parameters
        conversation_id = self.request.GET.get('conversation_id')
        if conversation_id:
            context['conversation_id'] = conversation_id
        else:
            context['conversation_id'] = None
        return context
    
    def post(self, request, *args, **kwargs):
        
        #retrieve conversation_id
        conversation_id = request.GET.get('conversation_id')

        if not conversation_id:
            #if converation_id is missing:
            return redirect('interactionapp:conversations')
        
        # Get the Conversation object; ensure it belongs to the current user
        conversation = get_object_or_404(
            klass=Conversation,
            pk=conversation_id,
            user=request.user
        )
        #get question response
        life_satisfaction = request.POST.get('life_satisfaction')
        stress_level = request.POST.get('stress_level')

        #render the same page with warning sign
        if not (life_satisfaction and stress_level):
            context = self.get_context_data()
            context['error'] =  "Please answer all questions."
            return self.render_to_response(context)
        
        # intaniate new Session object
        new_session = Session.objects.create(
            conversation=conversation,
            start_time=timezone.now(),
            q_pre_life_satisfaction=int(life_satisfaction),
            q_pre_stress_level=int(stress_level),
            is_active=True,
        )
        # Redirect to the chatting page with the new session's primary key
        return redirect(reverse('interactionapp:chat', kwargs={'session_pk': new_session.pk}))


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

        # Save the survey responses in the Session.
        # For demonstration, we save them as a JSON string in the summary_notes field.
        survey_data = {
            'post_sess_personal': post_sess_personal,
            'post_sess_meaning': post_sess_meaning,
            'post_stress_level': post_stress_level,
        }
        session.q_pos_sess_personal = post_sess_personal
        session.q_pos_sess_meaning = post_sess_meaning
        session.q_pos_stress_level = post_stress_level
        session.summary_notes = generate_session_summary(session)
        session.end_time = timezone.now()
        session.is_active = False  # Mark the session as ended.
        session.save()

        # Redirect the user back to the conversation list view.
        return redirect(f"{reverse('interactionapp:conversations')}?selected={session.conversation.pk}")
