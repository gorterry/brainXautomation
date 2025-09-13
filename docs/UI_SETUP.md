# Next.js UI Setup Guide

## Overview

This guide walks you through setting up the Next.js frontend for the Enterprise AI Automation Platform with Keycloak authentication, HITL workflows, and comprehensive management interfaces.

## Prerequisites

- **Node.js 18+**
- **npm or yarn**
- **Running Backend API** (FastAPI on port 8000)
- **Keycloak Server** (configured with proper realm and client)

## Installation

### 1. Install Dependencies

```bash
cd ui
npm install
```

### 2. Environment Configuration

Copy the environment template:

```bash
cp .env.example .env.local
```

Update `.env.local` with your configuration:

```bash
# NextAuth Configuration
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-super-secret-key-change-in-production

# Keycloak Configuration
KEYCLOAK_CLIENT_ID=eaa-client
KEYCLOAK_CLIENT_SECRET=your-keycloak-client-secret
KEYCLOAK_ISSUER=http://localhost:8080/auth/realms/eaa-realm

# API Configuration
NEXT_PUBLIC_API_URL=http://localhost:8000

# Environment
NODE_ENV=development
```

### 3. Keycloak Client Setup

In your Keycloak admin console:

1. **Create Realm**: `eaa-realm`
2. **Create Client**: `eaa-client`
3. **Client Configuration**:
   - Client Protocol: `openid-connect`
   - Access Type: `confidential`
   - Valid Redirect URIs: `http://localhost:3000/api/auth/callback/keycloak`
   - Web Origins: `http://localhost:3000`

4. **Create Roles**:
   - `admin` - Full system access
   - `operator` - Task and source management
   - `viewer` - Read-only access
   - `approver` - HITL approval permissions

5. **Create Users** and assign appropriate roles

## Development

### Start Development Server

```bash
npm run dev
```

The application will be available at `http://localhost:3000`

### Build for Production

```bash
npm run build
npm start
```

## Features

### 🔐 Authentication & Authorization

- **Keycloak SSO Integration**
- **Role-based Access Control**
- **Session Management**
- **Automatic Token Refresh**

### 📊 Dashboard & Monitoring

- **Real-time System Status**
- **Task Progress Tracking**
- **Worker Queue Monitoring**
- **Performance Metrics**

### ✅ Human-in-the-Loop (HITL) Workflows

- **Approval Queue Management**
- **Task Review Interface**
- **Bulk Approval Actions**
- **Approval History Tracking**

### 📋 Task Management

- **Task Creation & Scheduling**
- **Progress Monitoring**
- **Error Handling & Retry**
- **Task Dependencies**

### 🗄️ Data Source Management

- **IMAP Source Configuration**
- **Connection Testing**
- **Ingestion Scheduling**
- **Source Statistics**

### 🔍 Audit & Compliance

- **Complete Audit Trail**
- **PII Data Tracking**
- **Security Event Monitoring**
- **Compliance Reporting**

### 💬 Chat & RAG Interface

- **LLM Chat Interface**
- **Document Search**
- **RAG Query Processing**
- **Streaming Responses**

## UI Components

### Core Components

- **Authentication Pages**: Login, error handling
- **Dashboard**: System overview and statistics
- **Task Management**: Creation, monitoring, approval
- **Source Management**: Configuration and monitoring
- **Audit Logs**: Security and compliance tracking
- **Chat Interface**: LLM interaction and RAG queries

### Design System

- **Tailwind CSS**: Utility-first styling
- **Radix UI**: Accessible component primitives
- **Lucide Icons**: Consistent iconography
- **Dark/Light Mode**: Theme switching
- **Responsive Design**: Mobile-first approach

## API Integration

### HTTP Client Configuration

```typescript
// lib/api.ts
import axios from 'axios'
import { getSession } from 'next-auth/react'

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL,
  timeout: 30000,
})

// Automatic token injection
api.interceptors.request.use(async (config) => {
  const session = await getSession()
  if (session?.accessToken) {
    config.headers.Authorization = `Bearer ${session.accessToken}`
  }
  return config
})
```

### Query Management

- **TanStack Query**: Server state management
- **Automatic Refetching**: Real-time data updates
- **Optimistic Updates**: Improved UX
- **Error Handling**: Graceful error recovery

## Deployment

### Docker Deployment

```bash
# Build image
docker build -t eaa-ui .

# Run container
docker run -p 3000:3000 \
  -e NEXTAUTH_URL=https://your-domain.com \
  -e KEYCLOAK_ISSUER=https://keycloak.your-domain.com/auth/realms/eaa-realm \
  -e NEXT_PUBLIC_API_URL=https://api.your-domain.com \
  eaa-ui
```

### Docker Compose Integration

Add to your main `docker-compose.yml`:

```yaml
services:
  frontend:
    build:
      context: ./ui
      dockerfile: Dockerfile
    container_name: eaa-frontend
    restart: unless-stopped
    environment:
      NEXTAUTH_URL: https://your-domain.com
      NEXTAUTH_SECRET: ${NEXTAUTH_SECRET}
      KEYCLOAK_CLIENT_ID: eaa-client
      KEYCLOAK_CLIENT_SECRET: ${KEYCLOAK_CLIENT_SECRET}
      KEYCLOAK_ISSUER: https://keycloak.your-domain.com/auth/realms/eaa-realm
      NEXT_PUBLIC_API_URL: https://api.your-domain.com
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.frontend.rule=Host(\`your-domain.com\`)"
      - "traefik.http.routers.frontend.tls=true"
      - "traefik.http.services.frontend.loadbalancer.server.port=3000"
    networks:
      - eaa-network
```

### Environment Variables

**Production Environment Variables:**

```bash
# Required
NEXTAUTH_URL=https://your-domain.com
NEXTAUTH_SECRET=your-super-secret-production-key
KEYCLOAK_CLIENT_ID=eaa-client
KEYCLOAK_CLIENT_SECRET=your-keycloak-client-secret
KEYCLOAK_ISSUER=https://keycloak.your-domain.com/auth/realms/eaa-realm
NEXT_PUBLIC_API_URL=https://api.your-domain.com

# Optional
NODE_ENV=production
LOG_LEVEL=info
```

## Customization

### Theming

Update `tailwind.config.js` for custom colors:

```javascript
module.exports = {
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        // Add your brand colors
      },
    },
  },
}
```

### Adding New Pages

1. Create page component in `app/dashboard/`
2. Add navigation item to `components/layout/sidebar.tsx`
3. Update authentication logic if needed

### Custom Components

```typescript
// components/custom/my-component.tsx
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export function MyComponent() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Custom Component</CardTitle>
      </CardHeader>
      <CardContent>
        {/* Your content */}
      </CardContent>
    </Card>
  )
}
```

## Troubleshooting

### Common Issues

**1. Authentication Not Working**
```bash
# Check Keycloak configuration
curl http://localhost:8080/auth/realms/eaa-realm/.well-known/openid_configuration

# Verify client secret matches
```

**2. API Calls Failing**
```bash
# Check CORS configuration in FastAPI
# Verify API URL is correct
# Check network connectivity
```

**3. Build Errors**
```bash
# Clear Next.js cache
rm -rf .next
npm run build

# Check TypeScript errors
npm run type-check
```

**4. Styling Issues**
```bash
# Rebuild Tailwind
npm run build

# Check for CSS conflicts
```

### Debug Mode

Enable debug logging:

```bash
DEBUG=* npm run dev
```

## Performance Optimization

### Image Optimization

```typescript
// next.config.js
module.exports = {
  images: {
    domains: ['your-cdn-domain.com'],
    formats: ['image/webp', 'image/avif'],
  },
}
```

### Bundle Analysis

```bash
npm install --save-dev @next/bundle-analyzer
ANALYZE=true npm run build
```

### Caching Strategy

- **Static Assets**: Long-term caching
- **API Responses**: Short-term caching with invalidation
- **User Sessions**: Secure HTTP-only cookies

## Security

### Content Security Policy

```typescript
// next.config.js
const securityHeaders = [
  {
    key: 'Content-Security-Policy',
    value: "default-src 'self'; script-src 'self' 'unsafe-eval'; style-src 'self' 'unsafe-inline';"
  }
]

module.exports = {
  async headers() {
    return [
      {
        source: '/(.*)',
        headers: securityHeaders,
      },
    ]
  },
}
```

### Environment Security

- **Never commit secrets** to version control
- **Use environment variables** for configuration
- **Rotate secrets regularly**
- **Enable HTTPS** in production

## Monitoring

### Error Tracking

```typescript
// lib/monitoring.ts
import * as Sentry from '@sentry/nextjs'

Sentry.init({
  dsn: process.env.SENTRY_DSN,
  environment: process.env.NODE_ENV,
})
```

### Analytics

```typescript
// lib/analytics.ts
import { Analytics } from '@vercel/analytics/react'

export function AnalyticsProvider({ children }) {
  return (
    <>
      {children}
      <Analytics />
    </>
  )
}
```

## Testing

### Unit Tests

```bash
npm install --save-dev @testing-library/react @testing-library/jest-dom jest
npm test
```

### E2E Tests

```bash
npm install --save-dev playwright
npx playwright test
```

## Support

- **Documentation**: Check `/docs` directory
- **API Reference**: Available at `/api/docs`
- **GitHub Issues**: Report bugs and feature requests
- **Community**: Join our Discord server

---

**Last Updated**: September 12, 2025  
**Version**: 1.0.0-mvp
