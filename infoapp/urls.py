from django.urls import path
from . import views

app_name = "infoapp"

urlpatterns = [
    path("about/", views.about_view, name="about"),
    path("resources/", views.resource_view, name="resource"),
]