"""
SERIALIZADORES REST (API/SERIALIZERS.PY) - KOTODUO

Transforma modelos a JSON para endpoints REST y registra automáticamente
cada evento en la tabla AuditoriaLog.
"""

from rest_framework import serializers
from django.db import transaction
from .models import CustomUser, Insumo, Proyecto, AuditoriaLog


class CustomUserSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    display_name = serializers.ReadOnlyField()
    inicial = serializers.ReadOnlyField()

    class Meta:
        model = CustomUser
        fields = [
            'id', 'nombre_completo', 'display_name', 'inicial',
            'username', 'email', 'role', 'role_display',
            'is_active', 'bloqueado_por_intentos', 'password'
        ]
        extra_kwargs = {
            'password': {'write_only': True, 'min_length': 6, 'required': False},
        }

    def validate_password(self, value):
        if value and len(value) < 6:
            raise serializers.ValidationError("La contraseña debe tener mínimo 6 caracteres.")
        return value

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        if not password or len(password) < 6:
            raise serializers.ValidationError({"password": "La contraseña debe tener mínimo 6 caracteres."})
        role = validated_data.get('role', 'COLABORADOR')
        validated_data['is_staff'] = (role == 'ADMINISTRADOR')
        user = CustomUser(**validated_data)
        user.set_password(password)
        user.save()

        request = self.context.get('request')
        actor = request.user if request and request.user.is_authenticated else None
        AuditoriaLog.objects.create(
            usuario=actor,
            accion="Agregó usuario",
            recurso_afectado=user.display_name,
            detalle=f"Usuario '{user.username}' creado con rol {user.get_role_display()}",
            metadata={'username': user.username, 'role': user.role}
        )
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.is_staff = (instance.role == 'ADMINISTRADOR')
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class InsumoSerializer(serializers.ModelSerializer):
    necesita_reposicion = serializers.ReadOnlyField()
    estado_label = serializers.ReadOnlyField()

    class Meta:
        model = Insumo
        fields = [
            'id', 'nombre', 'categoria', 'unidad',
            'stock_actual', 'nivel_minimo',
            'necesita_reposicion', 'estado_label',
            'fecha_creacion', 'fecha_actualizacion'
        ]

    @transaction.atomic
    def create(self, validated_data):
        insumo = super().create(validated_data)
        request = self.context.get('request')
        actor = request.user if request and request.user.is_authenticated else None
        AuditoriaLog.objects.create(
            usuario=actor,
            accion="Agregó insumo",
            recurso_afectado=insumo.nombre,
            detalle=f"Se registraron {insumo.stock_actual} {insumo.unidad}",
            metadata={'stock_nuevo': insumo.stock_actual, 'unidad': insumo.unidad}
        )
        return insumo

    @transaction.atomic
    def update(self, instance, validated_data):
        stock_previo = instance.stock_actual
        insumo = super().update(instance, validated_data)
        request = self.context.get('request')
        actor = request.user if request and request.user.is_authenticated else None
        AuditoriaLog.objects.create(
            usuario=actor,
            accion="Actualizó stock",
            recurso_afectado=insumo.nombre,
            detalle=f"Stock actualizado a {insumo.stock_actual} {insumo.unidad}",
            metadata={
                'stock_previo': stock_previo,
                'stock_nuevo': insumo.stock_actual,
                'unidad': insumo.unidad
            }
        )
        return insumo


class ProyectoSerializer(serializers.ModelSerializer):
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    esta_en_curso = serializers.ReadOnlyField()

    class Meta:
        model = Proyecto
        fields = [
            'id', 'nombre', 'cliente', 'tipo_trabajo',
            'fecha_entrega', 'estado', 'estado_display',
            'progreso', 'esta_en_curso', 'fecha_creacion'
        ]

    @transaction.atomic
    def create(self, validated_data):
        request = self.context.get('request')
        actor = request.user if request and request.user.is_authenticated else None
        estado = validated_data.get('estado', 'EN_DISENO')
        if 'progreso' not in validated_data:
            validated_data['progreso'] = Proyecto.PROGRESO_POR_ESTADO.get(estado, 30)
        validated_data['creado_por'] = actor

        proyecto = super().create(validated_data)
        AuditoriaLog.objects.create(
            usuario=actor,
            accion="Creó proyecto",
            recurso_afectado=proyecto.nombre,
            detalle=f"Proyecto creado · {proyecto.tipo_trabajo}",
            metadata={'cliente': proyecto.cliente, 'tipo_trabajo': proyecto.tipo_trabajo}
        )
        return proyecto

    @transaction.atomic
    def update(self, instance, validated_data):
        estado_previo = instance.get_estado_display()
        if 'estado' in validated_data and 'progreso' not in validated_data:
            validated_data['progreso'] = Proyecto.PROGRESO_POR_ESTADO.get(
                validated_data['estado'], instance.progreso
            )
        proyecto = super().update(instance, validated_data)
        request = self.context.get('request')
        actor = request.user if request and request.user.is_authenticated else None
        AuditoriaLog.objects.create(
            usuario=actor,
            accion="Actualizó proyecto",
            recurso_afectado=proyecto.nombre,
            detalle=f"Estado actualizado: {estado_previo} → {proyecto.get_estado_display()} ({proyecto.progreso}%)",
            metadata={'estado': proyecto.estado, 'progreso': proyecto.progreso}
        )
        return proyecto


class AuditoriaLogSerializer(serializers.ModelSerializer):
    usuario_nombre = serializers.ReadOnlyField(source='usuario.display_name')
    usuario_inicial = serializers.ReadOnlyField(source='usuario.inicial')

    class Meta:
        model = AuditoriaLog
        fields = [
            'id', 'fecha_hora', 'usuario', 'usuario_nombre',
            'usuario_inicial', 'accion', 'recurso_afectado',
            'detalle', 'metadata'
        ]