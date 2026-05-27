from django.urls import path
from . views import registrar_prestamo, registrar_abono,buscar_prestamo_por_cedula

urlpatterns = [
    path('',registrar_prestamo, name='registrar_prestamo'),
    path('buscar/', buscar_prestamo_por_cedula, name='buscar_prestamo'),
    path('abono/<int:id>/', registrar_abono, name='registrar_abono'),
]