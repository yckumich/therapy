# Create your views here.
from django.shortcuts import render

def about_view(request):
    return render(request, "infoapp/about.html")

def resource_view(request):
    return render(request, "infoapp/resources.html")