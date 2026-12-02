FROM node:22-alpine

WORKDIR /app

# Install dependencies first so this layer is cached until package.json changes.
COPY package.json package-lock.json* ./
RUN npm install --no-audit --no-fund

COPY . .

EXPOSE 5173
CMD ["npm", "run", "dev"]
