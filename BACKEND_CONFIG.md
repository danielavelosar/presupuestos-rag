# Configuración del Backend para Constructor AI

## Problema Identificado

El frontend desplegado en Vercel (presupuestos-rag.vercel.app) no puede conectarse al backend que corre localmente en Docker porque están en redes diferentes.

## Soluciones Disponibles

### Opción 1: Desplegar el Backend en un Servicio en la Nube (RECOMENDADO)

Para que tu aplicación funcione desde cualquier dispositivo (celular, tablet, etc.), necesitas desplegar el backend en un servicio accesible públicamente.

#### Servicios Recomendados:

**Railway.app** (Fácil y con tier gratuito)
1. Crear cuenta en railway.app
2. Crear nuevo proyecto
3. Conectar tu repositorio de GitHub
4. Configurar variables de entorno:
   - `OPENAI_API_KEY`: Tu API key de OpenAI
   - `CHROMA_HOST`: localhost
   - `CHROMA_PORT`: 8000
   - `COLLECTION_NAME`: constructor_apu
5. Railway te dará una URL pública tipo: `https://tu-app.railway.app`
6. Actualizar `public/config.js` con esa URL:
   ```javascript
   window.BACKEND_URL = 'https://tu-app.railway.app';
   ```
7. Hacer commit y push para que Vercel se actualice

**Render.com** (Alternativa similar)
- Pasos similares a Railway
- También tiene tier gratuito
- Te da una URL tipo: `https://tu-app.onrender.com`

**Fly.io** (Más configuración pero muy potente)
- Requiere usar Docker (que ya tienes configurado)
- Excelente para aplicaciones con base de datos

### Opción 2: Usar Túnel Público (ngrok) - Para Desarrollo/Pruebas

Si solo necesitas probar desde tu celular temporalmente:

1. Instalar ngrok: https://ngrok.com/download
2. Iniciar tu backend local:
   ```bash
   docker-compose up
   ```
3. En otra terminal, ejecutar:
   ```bash
   ngrok http 8000
   ```
4. ngrok te dará una URL pública temporal tipo: `https://abc123.ngrok.io`
5. Actualizar `public/config.js`:
   ```javascript
   window.BACKEND_URL = 'https://abc123.ngrok.io';
   ```
6. Hacer commit y push

**NOTA**: La URL de ngrok cambia cada vez que reinicias, es solo para desarrollo.

### Opción 3: Acceso Local desde el Celular (Red LAN)

Si tu celular está en la misma red WiFi que tu computadora:

1. Obtener la IP local de tu computadora:
   - Windows: `ipconfig` (busca IPv4, ej: 192.168.1.100)
   - Mac/Linux: `ifconfig` (busca inet, ej: 192.168.1.100)

2. Asegúrate que el firewall permita conexiones en el puerto 8000

3. Actualizar `public/config.js`:
   ```javascript
   window.BACKEND_URL = 'http://192.168.1.100:8000';
   ```
   (Reemplaza con tu IP real)

4. Hacer commit y push

**LIMITACIÓN**: Solo funcionará cuando tu celular esté en la misma red WiFi.

## Configuración Actual

Ahora el frontend tiene un sistema inteligente que:
- Si accedes desde `localhost`, usa `http://localhost:8000` automáticamente
- Si accedes desde Vercel, busca la configuración en `window.BACKEND_URL`
- Si no hay configuración, intenta usar el mismo dominio

## Cómo Configurar la URL del Backend

Edita el archivo `public/config.js`:

```javascript
// Para backend en Railway:
window.BACKEND_URL = 'https://tu-app.railway.app';

// Para backend en Render:
window.BACKEND_URL = 'https://tu-app.onrender.com';

// Para ngrok temporal:
window.BACKEND_URL = 'https://abc123.ngrok.io';

// Para IP local (misma red WiFi):
window.BACKEND_URL = 'http://192.168.1.100:8000';

// Para no configurar nada (usar mismo origen):
window.BACKEND_URL = undefined;
```

Después de cualquier cambio en `public/config.js`:
```bash
git add public/config.js
git commit -m "Update backend URL"
git push
```

Vercel se desplegará automáticamente con la nueva configuración.

## Recomendación Final

Para producción, lo ideal es:
1. Desplegar el backend en Railway o Render (GRATIS)
2. Configurar HTTPS (que viene automático con estos servicios)
3. Actualizar `public/config.js` con la URL permanente
4. Tu app funcionará desde cualquier dispositivo en cualquier red

## Verificar que Funciona

Después de desplegar y configurar:
1. Abre la consola del navegador (F12)
2. Deberías ver: `API Base URL: https://tu-backend-url.com`
3. Intenta hacer una consulta
4. Revisa los logs de Docker o del servicio cloud para ver las peticiones

## Comandos Útiles

Ver logs del backend local:
```bash
docker-compose logs -f api
```

Reconstruir después de cambios:
```bash
docker-compose down
docker-compose up --build
```

Ver estado de los contenedores:
```bash
docker-compose ps
```
