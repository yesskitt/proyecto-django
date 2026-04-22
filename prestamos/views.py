from django.shortcuts import render, redirect
from .models import Prestamo

def registrar_prestamo(request):
    if request.method == 'POST':
        nombre_deudor = request.POST.get('nombre_deudor','').strip()
        cedula = request.POST.get('cedula','').strip()
        telefono = request.POST.get('telefono','').strip()
        direccion = request.POST.get('direccion','').strip()
        monto = request.POST.get('monto','').strip()
        porcentaje = request.POST.get('porcentaje','').strip()

        nombre_fiador = request.POST.get('nombre_fiador', '').strip()
        cedula_fiador = request.POST.get('cedula_fiador', '').strip()
        telefono_fiador = request.POST.get('telefono_fiador', '').strip()
        direccion_fiador = request.POST.get('direccion_fiador', '').strip()

        if not nombre_deudor or not cedula or not telefono or not direccion or not monto or not porcentaje:
            return render(request, 'prestamos/registrar_prestamo.html', {
                'mensaje': 'Todos los campos son obligatorios',
                'tipo': 'error'
            })
        
        try : 
            monto = float(monto)
            porcentaje = int(porcentaje)
        except ValueError:
             return render(request, 'prestamos/registrar_prestamo.html', {
                 'mensaje': 'Monto o porcentaje inválido',
                 'tipo': 'error'
             })
        
        if monto <= 0:
            return render(request, 'prestamos/registrar_prestamo.html', {
                'mensaje': 'El monto debe ser mayor a 0', 
                'tipo': 'error'
            })
        
        if Prestamo.objects.filter(cedula=cedula).exists():
            return render(request, 'prestamos/registrar_prestamo.html', {
                'mensaje': 'Esta cédula ya está registrada',
                'tipo': 'error'
            })

        Prestamo.objects.create(
            nombre_deudor=nombre_deudor,
            cedula=cedula,
            telefono=telefono,
            direccion=direccion,
            monto=monto,
            porcentaje=porcentaje,
            nombre_fiador=nombre_fiador or None,
            cedula_fiador=cedula_fiador or None,
            telefono_fiador=telefono_fiador or None,
            direccion_fiador=direccion_fiador or None,
        )

        return render(request, 'prestamos/registrar_prestamo.html', {
            'mensaje': 'Préstamo guardado correctamente',
            'tipo': 'exito'
        })
    
    return render(request, 'prestamos/registrar_prestamo.html')

