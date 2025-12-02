

# Deployment Guide

## Frontend Deployment to Vercel

### Prerequisites
- Vercel CLI installed: `npm install -g vercel`
- Vercel account

### Deployment Steps

1. **Navigate to project directory:**
   ```bash
   cd C:\Users\TRABAJO\code\proyectos\presupuestos-rag
   ```

2. **Deploy to Vercel:**
   ```bash
   vercel --prod
   ```

3. **Configure Backend URL:**
   After deployment, you need to update the backend API URL in `/public/index.html`:
   ```javascript
   window.BACKEND_API_URL = 'YOUR_BACKEND_URL_HERE';
   ```

   Replace `YOUR_BACKEND_URL_HERE` with your actual backend URL (e.g., `https://your-backend.com`)

### Backend Configuration

For the frontend to work properly, your backend needs to:

1. **Enable CORS** - Allow requests from your Vercel domain
2. **Be publicly accessible** - Your backend API must be reachable from the internet

Add CORS configuration in your FastAPI app:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-vercel-app.vercel.app"],  # Update with your Vercel URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Testing from Mobile

1. Once deployed, Vercel will give you a URL like: `https://your-app.vercel.app`
2. Open this URL from your mobile browser
3. The responsive design will automatically activate for mobile devices
4. The sidebar will be collapsible with a hamburger menu icon

### Features in Mobile View

- **Hamburger Menu**: Toggle sidebar visibility
- **Overlay**: Dark overlay when sidebar is open
- **Auto-close**: Sidebar closes after selecting a filter or recent query
- **Responsive Layout**: Optimized for screens <= 768px width

### Environment Variables (Optional)

You can also configure the backend URL using Vercel environment variables:

1. Go to your Vercel project settings
2. Add environment variable: `BACKEND_API_URL`
3. Update the script in `index.html` to use it

### Troubleshooting

- **CORS errors**: Make sure your backend allows requests from the Vercel domain
- **API not reachable**: Ensure your backend is publicly accessible
- **Sidebar not working**: Clear browser cache and reload
