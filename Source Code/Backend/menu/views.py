
from django.shortcuts import render
from .models import Menu

def home(request):
    menu_items = Menu.objects.all()
    context = {
    "menu_items": menu_items
    }
    return render(request, "home.html", context)
