# Stage 1: Build the Vue application
FROM node:20.15-alpine AS builder

WORKDIR /app

# Install dependencies
COPY package.json ./
RUN npm install --registry=https://registry.npmmirror.com

# Copy project files
COPY . .

# Build the project (uni-app h5 build)
RUN npm run build

# Stage 2: Serve the application with Nginx
FROM nginx:alpine

# Add custom nginx config for SPA routing and API proxy
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy built assets from builder
COPY --from=builder /app/dist/build/h5 /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
