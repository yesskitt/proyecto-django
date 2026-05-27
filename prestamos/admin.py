
from django.contrib import admin
from .models import Prestamo,Abono

@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = ('nombre_deudor', 'cedula', 'monto','porcentaje','interes', 'total_pagar', 'saldo_restante','estado')

@admin.register(Abono)
class AbonoAdmin(admin.ModelAdmin):
    list_display = ('valor','prestamo','fecha')