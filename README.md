# StudioSmart

Plataforma web en Python (**FastAPI + SQLite**) para crear sesiones fotográficas familiares en formato collage, con 80 temáticas, gestión de clientes y créditos anti-hack, balanceo multi-clave con cola automática y panel de administración en `/admin`.

## Despliegue en Render (Web Service)

Este repositorio incluye `render.yaml` y `Procfile` listos para desplegar en [Render.com](https://render.com):

1. En Render selecciona **New + → Web Service** (o **Blueprint** para importar `render.yaml` automáticamente) y conecta el repositorio `https://github.com/Jonathanc1923/studiosmart`.
2. Configuración del Web Service:
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app:app --host 0.0.0.0 --port $PORT --workers 1`
   - **Health Check Path**: `/healthz`
   - **Disk (recomendado para persistencia)**: Mount Path `/var/data` (5 GB)
3. Variables de entorno en Render:
   - `DATA_DIR` = `/var/data` (para mantener la base SQLite y las fotos entre despliegues)
   - `COOKIE_SECURE` = `true`
   - `ADMIN_PASSWORD` = `Dosmil123#` (o la que prefieras)
   - `WHATSAPP_NUMBER` = tu número con código de país sin `+` (ej. `573001234567`)
   - **Claves API de Replicate (infinitas, con balanceo de carga y failover)**:
     - Opción A (lista en una sola variable): `REPLICATE_API_TOKENS` = `r8_clave1,r8_clave2,r8_clave3` (puedes agregar tantas como desees separadas por coma o salto de línea).
     - Opción B (variables individuales ilimitadas): `REPLICATE_API_TOKEN_1`, `REPLICATE_API_TOKEN_2`, `REPLICATE_API_TOKEN_3`, ..., `REPLICATE_API_TOKEN_N`.
     - También soporta `REPLICATE_API_TOKEN` o agregar claves adicionales desde `/admin`.

> **Importante:** usa `--workers 1` en Render para que el balanceador interno de claves API coordine la cola FIFO y garantice que nunca se usen dos trabajos simultáneos sobre la misma clave API.

## Cómo funciona el balanceador de claves y códigos de error

- **1 trabajo simultáneo por clave**: si la Clave #1 está generando una foto, las siguientes solicitudes usan automáticamente la Clave #2, #3, etc.
- **Cola automática**: si todas las claves están ocupadas, la solicitud espera en orden de llegada hasta que se desocupe una clave.
- **Failover por falta de créditos**: si una clave reporta falta de saldo (`402`) o token inválido (`401`), se marca y la foto se genera automáticamente con la siguiente clave operativa, registrando la alerta en `/admin`.
- **Códigos de error para clientes** (nunca se muestran errores técnicos al cliente; el detalle completo queda registrado en `/admin`):
  - `ERR-CRED-01`: Créditos insuficientes en la cuenta del cliente.
  - `ERR-IMG-02`: Fotografía de entrada no válida o rechazada.
  - `ERR-SRV-03`: Sin capacidad operativa en el proveedor (claves agotadas o inválidas).
  - `ERR-QUEUE-04`: Alta demanda (tiempo de espera en cola agotado).
  - `ERR-GEN-05`: Error inesperado durante la generación (créditos reembolsados automáticamente).

## Acceso

- **Sitio público y clientes**: `/`
- **Panel de administración**: escribir `/admin` directamente en la barra de direcciones (sin botón visible en el sitio público). Contraseña inicial: `Dosmil123#`.
