#!/bin/sh
set -eu

echo "[frontend] installing npm dependencies..."
npm install

echo "[frontend] starting Vite..."
exec npm run dev
