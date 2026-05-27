FROM node:20-bookworm-slim

WORKDIR /app

COPY package.json package-lock.json* ./

EXPOSE 5173

CMD ["sh", "-c", "npm install && npm run dev -- --host 0.0.0.0"]
