# Frontend: Vite/React build, served as static files by nginx.
#
# VITE_API_URL is baked in at build time (Vite inlines env vars into the JS
# bundle at build, not at container start), so it's passed as a build arg.

FROM node:20-slim AS build
WORKDIR /app

COPY package.json ./
RUN npm install

COPY . .

ARG VITE_API_URL=http://localhost:8080
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build


FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
    CMD wget -q -O /dev/null http://localhost:80/ || exit 1
