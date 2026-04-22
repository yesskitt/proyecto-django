
from django.contrib import admin
from .models import Prestamo

@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = ('nombre_deudor', 'cedula', 'monto', 'interes', 'total_pagar', 'saldo_restante')