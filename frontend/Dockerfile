# ============ BUILD STAGE ============
FROM node:20-alpine AS build

WORKDIR /app

COPY package*.json ./

# 优先用 package-lock.json (ci),否则退回 install
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

COPY . .
RUN npm run build

# ============ SERVE STAGE ============
FROM nginx:1.27-alpine AS runtime

RUN rm /etc/nginx/conf.d/default.conf

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
