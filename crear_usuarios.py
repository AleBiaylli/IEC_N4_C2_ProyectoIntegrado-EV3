from api.models import CustomUser

usuarios_equipo = [
    {
        "nombre_completo": "Alexander Lagos",
        "username": "alexander.lagos",
        "email": "alagos@kotoduo.cl",
        "password": "Kotoduo2026!",
        "role": "ADMINISTRADOR",
    },
    {
        "nombre_completo": "Benjamín Baraona",
        "username": "benjamin.baraona",
        "email": "bbaraona@kotoduo.cl",
        "password": "Kotoduo2026!",
        "role": "ADMINISTRADOR",
    },
    {
        "nombre_completo": "Camila Pérez",
        "username": "camila.perez",
        "email": "camila@kotoduo.cl",
        "password": "Kotoduo2026!",
        "role": "COLABORADOR",
    },
]

creados = 0
for data in usuarios_equipo:
    if not CustomUser.objects.filter(username=data["username"]).exists():
        es_admin = (data["role"] == "ADMINISTRADOR")
        CustomUser.objects.create_user(
            username=data["username"],
            email=data["email"],
            password=data["password"],
            nombre_completo=data["nombre_completo"],
            role=data["role"],
            is_staff=es_admin,
            is_superuser=es_admin,
        )
        creados += 1
        print(f"✅ {data['nombre_completo']} ({data['username']}) creado como {data['role']}.")
    else:
        print(f"⚠️ El usuario '{data['username']}' ya existe.")

print(f"\n🚀 Finalizado. Se crearon {creados} usuarios.")