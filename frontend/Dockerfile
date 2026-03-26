FROM nginx:1.25-alpine

# Copy static files
COPY index.html /usr/share/nginx/html/index.html

# Replace default Nginx config with our reverse-proxy config
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
