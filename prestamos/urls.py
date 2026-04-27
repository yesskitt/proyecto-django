from django.urls import path
from . views import registrar_prestamo, registrar_abono

urlpatterns = [
    path('',registrar_prestamo, name='registrar_prestamo'),
    path('abono/<int:id>/', registrar_abono, name='registrar_abono'),
]