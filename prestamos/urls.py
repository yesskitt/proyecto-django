from django.urls import path
from . import views

urlpatterns = [
    path('registrar/', views.registrar_prestamo, name='registrar_prestamo'),
]