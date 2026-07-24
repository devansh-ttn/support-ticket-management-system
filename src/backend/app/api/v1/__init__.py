"""Aggregate v1 API routers under `/api/v1`."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.routers import auth, comments, tickets, users

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(tickets.router)
api_router.include_router(comments.router)
