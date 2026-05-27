from django.shortcuts import render, get_object_or_404
from .models import Prestamo

def registrar_prestamo(request):
    if request.method == 'POST':
        nombre_deudor= request.POST.get('nombre_deudor','').strip()
        cedula= request.POST.get('cedula','').strip()
        telefono= request.POST.get('telefono','').strip()
        direccion= request.POST.get('direccion','').strip()
        porcentaje= request.POST.get('porcentaje','').strip()
        monto= request.POST.get('monto','').strip()

        nombre_fiador= request.POST.get('nombre_fiador','').strip()
        cedula_fiador= request.POST.get('cedula_fiador','').strip()
        telefono_fiador= request.POST.get('telefono_fiador','').strip()
        direccion_fiador= request.POST.get('direccion_fiador','').strip()

        if not nombre_deudor or not cedula or not telefono or not direccion or not porcentaje or not monto:
            return render(request, 'prestamos/registrar_prestamo.html',{
                'mensaje': 'Todos los campos son obligatorios',
                'tipo': 'error'
            })
        
        if not nombre_deudor.replace(" ","").isalpha():
            return render(request, 'prestamos/registrar_prestamo.html',{
                'mensaje': 'Incorrecto el nombre solo debe ser texto',
                'tipo': 'error'
            })
        
        if not telefono.isdigit():
            return render(request, 'prestamos/registrar_prestamo.html',{
                'mensaje': 'el telefono solo debe ser numerico',
                'tipo': 'error'
            })

        try:
            monto= float(monto)
            porcentaje= int(porcentaje)
        except ValueError:
            return render(request, 'prestamos/registrar_prestamo.html',{
                'mensaje': 'Monto o porcentaje invalidos',
                'tipo': 'error'
            })
        
        if monto <= 0 :
            return render(request, 'prestamos/registrar_prestamo.html',{
                'mensaje': 'El monto debe ser mayor a $ 0',
                'tipo': 'error'
            })
        
        if porcentaje <= 0 or porcentaje > 100:
            return render(request, 'prestamos/registrar_prestamo.html',{
                'mensaje': 'El porcentaje debe estar entre 0 y 99',
                'tipo': 'error'
            })
        
        if Prestamo.objects.filter(cedula=cedula).exists():
            for i in Prestamo.objects.filter(cedula=cedula):
                if i.estado() == 'pendiente':
                    return render(request, 'prestamos/registrar_prestamo.html',{
                        'mensaje': 'Ya existe un prestamo activo con esta cedula',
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
            direccion_fiador=direccion_fiador or None
        )

        return render(request, 'prestamos/registrar_prestamo.html',{
            'mensaje': 'El prestamo se guardo correctamente',
            'tipo': 'exito'
        })
    return render(request, 'prestamos/registrar_prestamo.html')
        

def registrar_abono(request,id):
    prestamo= get_object_or_404(Prestamo,id=id)

    if request.method == 'POST':
        abono = request.POST.get('abono','').strip()

        if not abono:
            return render(request, 'prestamos/abono.html',{
                'prestamo':prestamo,
                'mensaje': 'Debes ingresar un monto para realizar abono',
                'tipo': 'error'
            })
        
        try:
            abono = float(abono)
        except ValueError:
            return render(request, 'prestamos/abono.html',{
                'prestamo':prestamo,
                'mensaje':'Abono invalido,ingresa un valor correcto',
                'tipo':'error'
            })
        
        if abono <= 0:
            return render(request, 'prestamos/abono.html',{
                'prestamo':prestamo,
                'mensaje':'El abono debe ser mayor a $ 0',
                'tipo': 'error'
            })

        if abono > prestamo.saldo_restante():
            return render(request, 'prestamos/abono.html',{
                'prestamo':prestamo,
                'mensaje':'El abono excede la deuda',
                'tipo':'error'
            })
        
        if prestamo.estado() == "pagado":
            return render(request, 'prestamos/abono.html',{
                'prestamo':prestamo,
                'mensaje': 'No puedes abonar el prestamo ha sido pagado',
                'tipo': 'error'
            })
        
        prestamo.abonado += abono

        if prestamo.saldo_restante() <=0:
            prestamo.estado = 'pagado'
            mensaje = 'El prestamo ha sido totalmente pagado'
        else :
           mensaje = f'El abono se registro correctamente. | Saldo:${round(prestamo.saldo_restante(),2)}'

        prestamo.save()

        return render(request, 'prestamos/abono.html',{
            'prestamo':prestamo,
            'mensaje':mensaje,
            'tipo':'exito'
        })
    
    return render(request, 'prestamos/abono.html',{
        'prestamo':prestamo
    })


def buscar_prestamo_por_cedula(request):
    #captura los datos para hacer el filtro, definir variables para mensaje y tipo para no usar tanto return render,validaciones para la
    #busqueda no debe estar vacio,si ingreso por lo menos un filtro busca y filtra,guardar la infomacion en variables , 
    #valida si no existe ningun pretamo con los filtros y devuelve la respuesta al request enviado.
    cedula = request.GET.get('cedula','').strip()
    estado_filtro= request.GET.get('estado','').strip()

    mensaje =''
    tipo =''

    if not cedula and not estado_filtro:
        query= Prestamo.objects.none()
        mensaje='Ingresar una opcion para buscar '
        tipo='error'
    else:
        query = Prestamo.objects.all()

        if cedula:
            query= query.filter(cedula=cedula)
        
        if estado_filtro:
            prestamos=[]
            for p in query:
                if p.estado() == estado_filtro:
                    prestamos.append(p)
                    
            query = prestamos

    prestamos= query

    prestamos_pendientes= [p for p in prestamos if p.estado() == 'pendiente']
    prestamos_pendientes=len(prestamos_pendientes)
    prestamos_pagados=[p for p in prestamos if p.estado()=='pagado']
    prestamos_pagados = len(prestamos_pagados)
    total_prestado= sum(p.monto for p in prestamos)
    saldo_restante= sum(p.saldo_restante() for p in prestamos)
    total_prestamos= len(prestamos)

    if not prestamos:
        mensaje='no existe prestamo con esta informacion'
        tipo='error'
    
    return render (request, 'prestamos/buscar_cedula.html',{
        'prestamos':prestamos,
        'total_prestamos':total_prestamos,
        'pendientes':prestamos_pendientes,
        'pagados':prestamos_pagados,
        'total_prestado':total_prestado,
        'total_saldo_restante':saldo_restante,
        'mensaje':mensaje,
        'tipo':tipo

    })

                

       




    
            
        




    

    

        





















