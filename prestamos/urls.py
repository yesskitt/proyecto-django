from django.urls import path
from . views import registrar_prestamo, registrar_abono,buscar_prestamo_por_cedula,registrar_usuario,historial_abonos,ver_recibo,editar_prestamo,editar_deudor,editar_fiador

urlpatterns = [
    path('',registrar_prestamo, name='registrar_prestamo'),
    path('buscar/', buscar_prestamo_por_cedula, name='buscar_prestamo'),
    path('abono/<int:id>/', registrar_abono, name='registrar_abono'),
    path('registro/',registrar_usuario, name='registrar_usuario'),
    path('historial/<int:id>/',historial_abonos,name='historial_abonos'),
    path('recibo/<int:id>/', ver_recibo, name='ver_recibo'),
    path('editar/<int:id>/',editar_prestamo,name='editar_prestamo'),
    path('editar-deudor/<int:id>/',editar_deudor,name='editar_deudor'),
    path('editar-fiador/<int:id>/',editar_fiador,name='editar_fiador'),
]

