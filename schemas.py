# schemas.py
from pydantic import BaseModel, Field
from typing import Literal

class RAGAnswer(BaseModel):
    answer: str = Field(description="Текст ответа на русском языке")
    source_ids: list[str] = Field(
        description="ID фрагментов (chunk_id), которые подтверждают ответ. Минимум один для статусов answered/partial.",
        default_factory=list,
    )
    status: Literal["answered", "partial", "insufficient_context"] = Field(
        description=(
            "answered — источники полностью подтверждают ответ; "
            "partial — источники подтверждают только часть; "
            "insufficient_context — в корпусе нет нужных сведений."
        )
    )