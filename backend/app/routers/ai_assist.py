from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app import ai_assist
from app.website_extractor import WebsiteFetchError, fetch_website_text

router = APIRouter(prefix="/api")


class AiAssistRequest(BaseModel):
    url: str


@router.post("/ai-assist")
def run_ai_assist(body: AiAssistRequest):
    if not body.url or not body.url.strip():
        raise HTTPException(status_code=400, detail="A website URL is required")

    try:
        site = fetch_website_text(body.url)
    except WebsiteFetchError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        raw = ai_assist.get_suggestions(site["title"], site["url"], site["text"])
    except ai_assist.AiAssistError as e:
        raise HTTPException(status_code=502, detail=str(e))

    suggestions = ai_assist.map_suggestions_to_fields(raw)

    return {
        "source_url": site["url"],
        "company_summary": raw.get("company_summary", ""),
        "suggestions": suggestions,
        "suggestion_count": len(suggestions),
    }
