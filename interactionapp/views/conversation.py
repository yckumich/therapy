from django.views.generic import CreateView, DetailView, UpdateView, DeleteView, ListView
from ..forms import ConversationCreationForm, ConversationUpdateForm
from ..models import Conversation, ConversationTemplate, SessionTemplate, QuestionTemplate
from django.contrib.admin.views.decorators import staff_member_required
from django.urls import reverse, reverse_lazy
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect



# ---------CONVERSATION VIEWS---------
class ConversationCreateView(CreateView):
    model = Conversation
    form_class = ConversationCreationForm
    template_name = 'interactionapp/conversation_create.html'

    def form_valid(self, form):
        temp_conversation = form.save(commit=False)
        temp_conversation.user = self.request.user
        temp_conversation.save()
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
                context['session_list'] = selected_conversation.session_set.all().order_by('start_time')
            except Conversation.DoesNotExist:
                context['selected_conversation'] = None
                context['session_list'] = None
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
    
    if selected_id:
        # Attempt to retrieve the selected template
        selected_conversation_template = get_object_or_404(ConversationTemplate, pk=selected_id)
        # Get all session templates for this conversation template
        session_template_list = selected_conversation_template.sessiontemplate_set.order_by('session_order')
    
    context = {
        'conversation_template_list': conversation_templates,
        'selected_conversation_template': selected_conversation_template,
        'session_template_list': session_template_list,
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
def session_template_builder(request):
    ...