from fastapi import APIRouter

from app.api.v1 import catalog, chat, health, intent, reports, sentiment, telegram

# Each feature router owns its full /api/v1 prefix, including the team's AI routers.
router = APIRouter()
router.include_router(health.router)
router.include_router(catalog.router)
router.include_router(chat.router)
router.include_router(intent.router)
router.include_router(sentiment.router)
router.include_router(reports.router)
router.include_router(telegram.router)
