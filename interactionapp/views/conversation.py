from django.views.generic import CreateView, DetailView, UpdateView, DeleteView, ListView
from ..forms import ConversationCreationForm, ConversationUpdateForm
from ..models import Conversation, ConversationTemplate, SessionTemplate, QuestionTemplate, Session, SessionQuestion
from django.contrib.admin.views.decorators import staff_member_required
from django.urls import reverse, reverse_lazy
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.db import transaction
from .session import get_session_structure_string



# ---------CONVERSATION VIEWS---------
class ConversationCreateView(CreateView):
    model = Conversation
    form_class = ConversationCreationForm
    template_name = 'interactionapp/conversation_create.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['conversation_templates'] = ConversationTemplate.objects.filter(is_visible=True)
        return context

    # @transaction.atomic
    def form_valid(self, form):
        template_id = self.request.POST.get('conversation_template_id')
        conversation_template = get_object_or_404(ConversationTemplate, pk=template_id)

        temp_conversation = form.save(commit=False)
        temp_conversation.user = self.request.user
        temp_conversation.topic = conversation_template.topic
        temp_conversation.save()

        # Copy Sessions and Questions
        session_templates = SessionTemplate.objects.filter(conversation_template=conversation_template)
        
        for s_template in session_templates:
            new_session = Session.objects.create(
                conversation=temp_conversation,
                session_template=s_template,
                planned_duration=s_template.planned_duration,
                current_allowed_duration=s_template.planned_duration,
                session_order=s_template.session_order,
                session_notes = s_template.session_notes,
            )

            for q_template in s_template.questiontemplate_set.all():
                SessionQuestion.objects.create(
                    session=new_session,
                    depth=q_template.depth,
                    question_text=q_template.question_text,
                    question_order=q_template.question_order,
                    reflection_type=q_template.reflection_type,
                    reflection_theme=q_template.reflection_theme,
                    is_asked=False,
                )

        return super().form_valid(form)
    

    def get_success_url(self):
        # Reverse the URL name for the conversation list view.
        url = reverse('interactionapp:conversations')
        # Append the query parameter 'selected' with the newly created conversation's pk.
        return f"{url}?selected={self.object.pk}"

class ConversationListView(ListView):
    model = Conversation
    context_object_name = 'conversation_list'
    template_name = 'conversation_list.html'

    def get_queryset(self):
        return Conversation.objects.filter(user=self.request.user).order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        selected_pk = self.request.GET.get('selected')

        if selected_pk:
            try:
                selected_conversation = Conversation.objects.prefetch_related(
                    'session_set__chatmessage_set'
                ).get(pk=selected_pk, user=self.request.user)
                context['selected_conversation'] = selected_conversation
                session_list = selected_conversation.session_set.all().order_by('session_order')
                
                # Convert to a list for looping and a dict for lookup by session_order
                context['session_list'] = session_list
                context['session_dict'] = {s.session_order: s for s in session_list}

            except Conversation.DoesNotExist:
                context['selected_conversation'] = None
                context['session_list'] = []
                context['session_dict'] = {}
        return context


class ConversationDetailView(DetailView):
    model = Conversation
    template_name = 'interactionapp/conversation_detail.html'

    def get_queryset(self):
        # Optionally prefetch the chat messages
        return Conversation.objects.prefetch_related(
            'session_set__chatmessage_set'
        )


class ConversationUpdateView(UpdateView):
    model = Conversation
    template_name = 'interactionapp/conversation_update.html'
    context_object_name = 'target_conversation'
    form_class = ConversationUpdateForm

    def get_success_url(self):
        # Reverse the URL name for the conversation list view.
        return reverse_lazy('interactionapp:conversation-detail', kwargs={'pk': self.object.pk})
    
    
class ConversationDeleteView(DeleteView):
    model = Conversation
    success_url = reverse_lazy('interactionapp:conversations')
    context_object_name = 'target_conversation'
    template_name = 'interactionapp/conversation_delete.html'
    

# @staff_member_required
# def ConversationBuildView(request):
#     return render(request, 'interactionapp/conversation_builder.html')


@staff_member_required
def conversation_template_list(request):
    """
    Shows a list of all ConversationTemplates on the left, and when one is selected (?selected=ID),
    shows the SessionTemplates for that ConversationTemplate on the right.
    """
    conversation_templates = ConversationTemplate.objects.filter(is_visible=True).order_by('-created_at')
    
    # 2. Identify if a template is selected (via ?selected=ID in URL)
    selected_id = request.GET.get('selected')
    selected_conversation_template = None
    session_template_list = None
    session_structures = {}
    
    if selected_id:
        # Attempt to retrieve the selected template
        selected_conversation_template = get_object_or_404(ConversationTemplate, pk=selected_id)
        # Get all session templates for this conversation template
        session_template_list = selected_conversation_template.sessiontemplate_set.order_by('session_order')

        for s in session_template_list:
            session_structures[s.id] = get_session_structure_string(s)
    
    context = {
        'conversation_template_list': conversation_templates,
        'selected_conversation_template': selected_conversation_template,
        'session_template_list': session_template_list,
        'session_structures': session_structures,
    }
    return render(request, 'interactionapp/conversation_template_list.html', context)

@staff_member_required
def conversation_template_create(request):
    """
    Display a form to create a new Conversation Template
    If it is POST request, create a ConversationTemplate and redirect to a session builder page
    """

    if request.method == "POST":
        topic = request.POST.get('topic')
        description = request.POST.get('description')

        if not topic:
            messages.warning(request, "Topic is required.")
            return redirect('interactionapp:conversation-template-create')
        
        new_conv_template = ConversationTemplate.objects.create(
            created_by=request.user,
            topic=topic,
            description=description,
        )
        return redirect('interactionapp:session-template-builder', template_id=new_conv_template.id)
    
    return render(request, 'interactionapp/conversation_template_create.html')


@staff_member_required
@transaction.atomic
def finalize_conversation_template(request, template_id):
    """
    Finalizes the ConversationTemplate creation and redirects to the list with it selected.
    """
    conversation = get_object_or_404(ConversationTemplate, pk=template_id)

    # Here you could perform any final cleanup or validation if needed.
    messages.success(request, "Conversation Template finalized successfully.")

    # Redirect to conversation list, selecting the one just finalized
    return redirect(f"{reverse('interactionapp:conversation-template-list')}?selected={conversation.pk}")
