FROM node:22-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
COPY services/apex-ui/package.json services/apex-ui/package.json
RUN npm ci
COPY services/apex-ui services/apex-ui
RUN npm run build

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends jq && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=build /app/services/apex-ui/dist /app
EXPOSE 80
CMD ["python", "-m", "http.server", "80"]
