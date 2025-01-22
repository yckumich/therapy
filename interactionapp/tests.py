from django.test import TestCase
from django.contrib.auth.models import User
from interactionapp.models import Session, Conversation, ChatMessage
from interactionapp.views.utils import get_session_history_as_text, generate_session_summary
from django.utils.timezone import now, timedelta


class UtilsTestCase(TestCase):
    def setUp(self):
        # Create a user
        self.user = User.objects.create_user(
            username="testuser", 
            password="testpassword"
        )

        # Create a conversation linked to the user
        self.conversation = Conversation.objects.create(
            user=self.user,
            topic="Test Conversation",
            description="A conversation for testing purposes"
        )

        # Create a session linked to the conversation
        self.session = Session.objects.create(
            conversation=self.conversation,
            start_time=now() + timedelta(minutes=30),
            end_time=now()
        )

        # Add chat messages to the session
        ChatMessage.objects.create(
            session=self.session,
            sender="user",
            message_text="Hello, how are you?",
            timestamp=self.session.start_time + timedelta(minutes=1)
        )
        ChatMessage.objects.create(
            session=self.session,
            sender="chatbot",
            message_text="I'm fine, thank you! How can I assist you?",
            timestamp=self.session.start_time + timedelta(minutes=2)
        )

    def test_get_session_history_as_text(self):
        # Retrieve all sessions
        sessions = Session.objects.all()
        print("**sessions: ", sessions)  # This should now return a QuerySet with one session

        # Assert that the QuerySet is not empty
        self.assertTrue(sessions.exists())

        # Test the utility function
        session_history = get_session_history_as_text(self.session)
        print("**session_history:\n", session_history, "\n")  # For debugging
        self.assertIn("Hello, how are you?", session_history)
        self.assertIn("I'm fine, thank you!", session_history)


from django.test import TestCase
from django.contrib.auth.models import User
from django.utils.timezone import make_aware
from datetime import datetime, timedelta
from interactionapp.models import Session, Conversation, ChatMessage

class GenerateSummaryTestCase(TestCase):
    def setUp(self):
        # 1) Create a user
        self.user = User.objects.create_user(
            username="test_user",
            password="some_strong_password"
        )

        # 2) Create a conversation linked to the user
        self.conversation = Conversation.objects.create(
            user=self.user,
            topic="COVID-19",
            description="I am struggling with the loss of job during the pandemic. My anxiety is getting worse over the time."
        )

        # 3) Create a session with all pre-/post-survey questions set to 7, summary_notes empty
        #    We'll pick a fixed date/time for demonstration (March 10, 2025, 9:30 AM).
        start_time_dt = make_aware(datetime(2025, 3, 10, 9, 30, 0))
        end_time_dt = start_time_dt + timedelta(minutes=30)

        self.session = Session.objects.create(
            conversation=self.conversation,
            start_time=start_time_dt,
            end_time=end_time_dt,
            summary_notes="",    # intentionally blank
            q_pre_life_satisfaction=7,
            q_pre_stress_level=7,
            q_pos_sess_personal=7,
            q_pos_sess_meaning=7,
            q_pos_stress_level=7
        )

        # 4) Create ChatMessages for the session
        #    Turn 1: Chatbot (initial)
        ChatMessage.objects.create(
            session=self.session,
            sender="chatbot",
            message_text="Hello, I’m here to talk about your experiences during the COVID-19 pandemic. How are you feeling today?",
            timestamp=start_time_dt + timedelta(seconds=10),
            is_initial=True
        )

        #    Turn 2: User
        ChatMessage.objects.create(
            session=self.session,
            sender="user",
            message_text="I've been having a really tough time since I lost my job. It's causing a lot of stress.",
            timestamp=start_time_dt + timedelta(seconds=30)
        )

        #    Turn 3: Chatbot
        ChatMessage.objects.create(
            session=self.session,
            sender="chatbot",
            message_text=(
                "That sounds very challenging. Losing a job can be overwhelming, especially during a pandemic. "
                "How have you been coping so far?"
            ),
            timestamp=start_time_dt + timedelta(seconds=50)
        )

        #    Turn 4: User
        ChatMessage.objects.create(
            session=self.session,
            sender="user",
            message_text="I’m trying to apply for new positions, but it’s been slow. I feel discouraged.",
            timestamp=start_time_dt + timedelta(seconds=70)
        )

        #    Turn 5: Chatbot (termination candidate)
        ChatMessage.objects.create(
            session=self.session,
            sender="chatbot",
            message_text="I hear you. These situations can take time to resolve. Would you like to end the session?",
            timestamp=start_time_dt + timedelta(seconds=90),
            is_termination_candidate=True
        )

        #    Turn 6: User (agrees to end)
        ChatMessage.objects.create(
            session=self.session,
            sender="user",
            message_text="Yes, I think I'd like to stop here for now.",
            timestamp=start_time_dt + timedelta(seconds=110)
        )

    def test_generate_session_summary(self):
        """
        In this test, we pretend to call generate_session_summary(self.session).
        We'll assert that the session.summary_notes is eventually populated (or you can do any checks you wish).
        """
        # Here you’d call your summary function:
        # summary = generate_session_summary(self.session)
        # self.session.summary_notes = summary
        # self.session.save()

        # For illustration, let's just check that we can retrieve messages and confirm the expected scenario.
        messages = self.session.chatmessage_set.order_by('timestamp')
        self.assertEqual(messages.count(), 6)

        # Example of how you might confirm the chain of messages is correct.
        first_message = messages.first()
        second_to_last = messages[4]  # index 4 is the 5th message (0-based index)
        last_message = messages.last()

        self.assertTrue(first_message.is_initial)  # The very first chatbot message is_initial
        self.assertTrue(second_to_last.is_termination_candidate)  # The second-to-last chatbot message
        self.assertIn("Yes, I think I'd like to stop", last_message.message_text)

        summary_response = generate_session_summary(self.session)
        self.session.summary_notes = summary_response
        self.session.save()

        print("******summary_response******\n")
        print(summary_response)
        print("\n******************************")
        # Optionally, if you had run generate_session_summary, you'd do:
        self.assertTrue(len(summary_response) > 0, "The summary should not be empty if the LLM call was successful.")

        # For now, let's pretend we stored the summary and just do a placeholder check:
        # self.assertTrue(self.session.summary_notes)  # or whatever check suits your needs
        pass
