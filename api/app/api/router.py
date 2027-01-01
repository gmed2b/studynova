from fastapi import APIRouter

from app.api.routes import auth, availabilities, concepts, exams, health, subjects

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, tags=["Compte"])
api_router.include_router(subjects.router, tags=["Matières"])
api_router.include_router(exams.router, tags=["Examens"])
api_router.include_router(availabilities.router, tags=["Disponibilités"])
api_router.include_router(concepts.router, tags=["Notions"])
