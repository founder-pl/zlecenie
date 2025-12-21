"""
Zlecenie.net - AI Service
Handles AI-powered order categorization, quality scoring, and creation assistance.
"""
import json
from typing import Optional, List, Dict, Any
from uuid import UUID
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.models import Category
from app.schemas import (
    AIOrderAnalysis, AIOrderQuestion, 
    AIOrderAssistantRequest, AIOrderAssistantResponse,
    AIConversationMessage
)


class AIService:
    """Service for AI-powered features."""
    
    def __init__(self):
        self.anthropic_key = settings.ANTHROPIC_API_KEY
        self.openai_key = settings.OPENAI_API_KEY
    
    async def analyze_order(
        self,
        title: str,
        description: str,
        db: AsyncSession
    ) -> AIOrderAnalysis:
        """
        Analyze order content for quality scoring and categorization.
        Uses Claude for natural language understanding.
        """
        # Get all categories for matching
        result = await db.execute(
            select(Category).where(Category.is_active == True)
        )
        categories = result.scalars().all()
        category_list = [{"id": str(c.id), "name": c.name, "slug": c.slug} for c in categories]
        
        prompt = f"""Przeanalizuj poniższe ogłoszenie zlecenia i zwróć szczegółową analizę w formacie JSON.

TYTUŁ: {title}

OPIS: {description}

DOSTĘPNE KATEGORIE:
{json.dumps(category_list, ensure_ascii=False, indent=2)}

Zwróć JSON z następującymi polami:
{{
    "suggested_category_id": "UUID najlepiej pasującej kategorii lub null",
    "suggested_category_name": "Nazwa kategorii",
    "quality_score": liczba 0-100 (ocena jakości ogłoszenia),
    "quality_issues": ["lista problemów z ogłoszeniem"],
    "suggested_improvements": ["lista sugestii jak poprawić ogłoszenie"],
    "price_estimate_min": liczba lub null (szacowana minimalna cena w PLN),
    "price_estimate_max": liczba lub null (szacowana maksymalna cena w PLN),
    "summary": "Krótkie podsumowanie zlecenia (max 200 znaków)"
}}

Kryteria oceny jakości (quality_score):
- 0-30: Bardzo słabe - brak szczegółów, niejasny zakres
- 31-50: Słabe - ogólnikowe, brak konkretów
- 51-70: Średnie - podstawowe informacje, ale brakuje szczegółów
- 71-85: Dobre - konkretne wymagania, jasny zakres
- 86-100: Doskonałe - pełne szczegóły, profesjonalne, gotowe do realizacji

Odpowiedz TYLKO prawidłowym JSON, bez żadnego dodatkowego tekstu."""

        try:
            if self.anthropic_key:
                response = await self._call_anthropic(prompt)
            elif self.openai_key:
                response = await self._call_openai(prompt)
            else:
                # Fallback - basic analysis without AI
                return self._basic_analysis(title, description, categories)
            
            # Parse JSON response
            data = json.loads(response)
            
            return AIOrderAnalysis(
                suggested_category_id=UUID(data["suggested_category_id"]) if data.get("suggested_category_id") else None,
                suggested_category_name=data.get("suggested_category_name"),
                quality_score=data.get("quality_score", 50),
                quality_issues=data.get("quality_issues", []),
                suggested_improvements=data.get("suggested_improvements", []),
                price_estimate_min=data.get("price_estimate_min"),
                price_estimate_max=data.get("price_estimate_max"),
                summary=data.get("summary", description[:200])
            )
            
        except Exception as e:
            print(f"AI analysis error: {e}")
            return self._basic_analysis(title, description, categories)
    
    async def generate_questions(
        self,
        title: str,
        description: str,
        category_name: Optional[str] = None
    ) -> List[AIOrderQuestion]:
        """
        Generate smart questions to improve order quality.
        """
        prompt = f"""Jesteś asystentem pomagającym stworzyć wysokiej jakości ogłoszenie zlecenia.

TYTUŁ ZLECENIA: {title}
OPIS: {description}
KATEGORIA: {category_name or 'Nieznana'}

Wygeneruj 3-5 pytań, które pomogą doprecyzować zlecenie i uczynić je bardziej wartościowym dla wykonawców.

Zwróć JSON array z pytaniami:
[
    {{
        "question": "Treść pytania",
        "question_type": "text|choice|date|number",
        "options": ["opcja1", "opcja2"] lub null dla text/date/number,
        "is_required": true/false,
        "reason": "Dlaczego to pytanie jest ważne"
    }}
]

Skup się na:
- Konkretnych wymaganiach technicznych
- Terminach i oczekiwaniach czasowych
- Budżecie i formie rozliczenia
- Lokalizacji (jeśli istotna)
- Doświadczeniu wymaganym od wykonawcy

Odpowiedz TYLKO prawidłowym JSON array."""

        try:
            if self.anthropic_key:
                response = await self._call_anthropic(prompt)
            elif self.openai_key:
                response = await self._call_openai(prompt)
            else:
                return self._default_questions()
            
            questions_data = json.loads(response)
            return [AIOrderQuestion(**q) for q in questions_data]
            
        except Exception as e:
            print(f"Question generation error: {e}")
            return self._default_questions()
    
    async def order_assistant(
        self,
        request: AIOrderAssistantRequest
    ) -> AIOrderAssistantResponse:
        """
        Interactive AI assistant for creating orders through conversation.
        """
        conversation_history = "\n".join([
            f"{m.role.upper()}: {m.content}" 
            for m in request.messages
        ])
        
        current_data = json.dumps(request.current_order_data or {}, ensure_ascii=False)
        
        prompt = f"""Jesteś przyjaznym asystentem pomagającym stworzyć ogłoszenie zlecenia na platformie Zlecenie.net.

HISTORIA KONWERSACJI:
{conversation_history}

AKTUALNIE ZEBRANE DANE:
{current_data}

Twoim zadaniem jest:
1. Zadawać pytania, by zebrać wszystkie potrzebne informacje
2. Pomagać użytkownikowi precyzyjnie opisać czego potrzebuje
3. Sugerować ulepszenia i doprecyzowania

Wymagane informacje do zebrania:
- Tytuł zlecenia (krótki, konkretny)
- Szczegółowy opis (minimum 50 znaków)
- Kategoria (IT, Marketing, Grafika, Dom, itp.)
- Budżet (widełki lub do uzgodnienia)
- Termin realizacji
- Lokalizacja (zdalnie/na miejscu)
- Dodatkowe wymagania

Zwróć JSON:
{{
    "message": "Twoja odpowiedź do użytkownika (przyjazna, pomocna)",
    "suggested_fields": {{"pole": "wartość"}} lub null,
    "questions": [lista pytań jeśli potrzebne] lub null,
    "is_complete": true jeśli masz wszystkie informacje,
    "quality_score": ocena 0-100 jeśli is_complete=true
}}

Bądź pomocny, cierpliwy i profesjonalny. Pisz po polsku."""

        try:
            if self.anthropic_key:
                response = await self._call_anthropic(prompt)
            elif self.openai_key:
                response = await self._call_openai(prompt)
            else:
                return AIOrderAssistantResponse(
                    message="Przepraszam, asystent AI jest tymczasowo niedostępny. Proszę wypełnić formularz ręcznie.",
                    is_complete=False
                )
            
            data = json.loads(response)
            return AIOrderAssistantResponse(**data)
            
        except Exception as e:
            print(f"Assistant error: {e}")
            return AIOrderAssistantResponse(
                message="Przepraszam, wystąpił błąd. Czy możesz powtórzyć?",
                is_complete=False
            )
    
    async def _call_anthropic(self, prompt: str) -> str:
        """Call Anthropic Claude API."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.anthropic_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json"
                },
                json={
                    "model": "claude-sonnet-4-20250514",
                    "max_tokens": 2000,
                    "messages": [{"role": "user", "content": prompt}]
                },
                timeout=30.0
            )
            response.raise_for_status()
            data = response.json()
            return data["content"][0]["text"]
    
    async def _call_openai(self, prompt: str) -> str:
        """Call OpenAI API."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.openai_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-4-turbo-preview",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 2000
                },
                timeout=30.0
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
    
    def _basic_analysis(
        self,
        title: str,
        description: str,
        categories: List[Category]
    ) -> AIOrderAnalysis:
        """Basic analysis without AI - fallback."""
        # Simple quality scoring based on length
        score = min(100, len(description) // 5 + len(title) // 2)
        
        issues = []
        improvements = []
        
        if len(description) < 100:
            issues.append("Opis jest zbyt krótki")
            improvements.append("Dodaj więcej szczegółów o wymaganiach")
        
        if len(title) < 20:
            issues.append("Tytuł jest zbyt krótki")
            improvements.append("Użyj bardziej opisowego tytułu")
        
        # Try to match category by keywords
        suggested_category = None
        title_lower = title.lower()
        desc_lower = description.lower()
        
        keywords_map = {
            "it-programowanie": ["strona", "aplikacja", "kod", "program", "software", "developer"],
            "grafika-design": ["logo", "grafik", "design", "wizytówka", "ulotka"],
            "marketing-reklama": ["marketing", "reklama", "seo", "facebook", "kampania"],
            "naprawy-serwis": ["naprawa", "serwis", "telefon", "komputer", "sprzęt"],
            "dom-ogrod": ["remont", "malowanie", "hydraulik", "elektryk", "ogród"]
        }
        
        for cat in categories:
            if cat.slug in keywords_map:
                for keyword in keywords_map[cat.slug]:
                    if keyword in title_lower or keyword in desc_lower:
                        suggested_category = cat
                        break
            if suggested_category:
                break
        
        return AIOrderAnalysis(
            suggested_category_id=suggested_category.id if suggested_category else None,
            suggested_category_name=suggested_category.name if suggested_category else None,
            quality_score=score,
            quality_issues=issues,
            suggested_improvements=improvements,
            price_estimate_min=None,
            price_estimate_max=None,
            summary=description[:200] if len(description) > 200 else description
        )
    
    def _default_questions(self) -> List[AIOrderQuestion]:
        """Default questions when AI is unavailable."""
        return [
            AIOrderQuestion(
                question="Jaki jest Twój budżet na to zlecenie?",
                question_type="choice",
                options=["Do 500 PLN", "500-2000 PLN", "2000-5000 PLN", "Powyżej 5000 PLN", "Do uzgodnienia"],
                is_required=True,
                reason="Pozwala wykonawcom ocenić czy zlecenie jest dla nich odpowiednie"
            ),
            AIOrderQuestion(
                question="Na kiedy potrzebujesz realizacji?",
                question_type="choice",
                options=["Pilne (do 3 dni)", "W tym tygodniu", "W tym miesiącu", "Elastyczny termin"],
                is_required=True,
                reason="Pomaga w planowaniu i wycenie"
            ),
            AIOrderQuestion(
                question="Czy zlecenie wymaga pracy na miejscu czy może być wykonane zdalnie?",
                question_type="choice",
                options=["Tylko zdalnie", "Tylko na miejscu", "Możliwe oba warianty"],
                is_required=True,
                reason="Kluczowe dla logistyki realizacji"
            )
        ]


# Singleton instance
ai_service = AIService()
