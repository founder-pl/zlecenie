#!/usr/bin/env python3
"""
Zlecenie.net - Database Seed Script
===================================

Seeds the database with sample data for development/testing.
Usage: python -m app.scripts.seed
"""

import asyncio
import random
from datetime import datetime, timedelta
from uuid import uuid4
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserType, UserStatus, VerificationStatus
from app.models.order import Order, OrderStatus, Category, EscrowStatus
from app.models.offer import Offer, OfferStatus, Contract, Milestone, MilestoneStatus


# Sample data
CATEGORIES = [
    {"name": "IT i Programowanie", "slug": "it-programowanie", "icon": "code", "color": "#3B82F6", "keywords": "programowanie, strona, aplikacja, software, kod, developer"},
    {"name": "Grafika i Design", "slug": "grafika-design", "icon": "palette", "color": "#8B5CF6", "keywords": "logo, grafika, design, ui, ux, branding"},
    {"name": "Marketing", "slug": "marketing", "icon": "megaphone", "color": "#EC4899", "keywords": "reklama, seo, social media, kampania, marketing"},
    {"name": "Tłumaczenia", "slug": "tlumaczenia", "icon": "language", "color": "#14B8A6", "keywords": "tłumaczenie, język, angielski, niemiecki, tekst"},
    {"name": "Pisanie i Redakcja", "slug": "pisanie-redakcja", "icon": "pencil", "color": "#F59E0B", "keywords": "artykuł, tekst, copywriting, blog, redakcja"},
    {"name": "Wideo i Animacja", "slug": "wideo-animacja", "icon": "video", "color": "#EF4444", "keywords": "film, montaż, animacja, youtube, wideo"},
    {"name": "Muzyka i Audio", "slug": "muzyka-audio", "icon": "music", "color": "#10B981", "keywords": "muzyka, nagranie, podcast, audio, dźwięk"},
    {"name": "Biznes i Finanse", "slug": "biznes-finanse", "icon": "briefcase", "color": "#6366F1", "keywords": "biznes plan, finanse, księgowość, analiza"},
    {"name": "Prawo", "slug": "prawo", "icon": "scale", "color": "#64748B", "keywords": "umowa, prawo, prawnik, regulamin, konsultacja"},
    {"name": "Budownictwo", "slug": "budownictwo", "icon": "home", "color": "#F97316", "keywords": "budowa, remont, projekt, architektura"},
    {"name": "Transport", "slug": "transport", "icon": "truck", "color": "#0EA5E9", "keywords": "przeprowadzka, transport, kurier, dostawa"},
    {"name": "Edukacja", "slug": "edukacja", "icon": "academic", "color": "#A855F7", "keywords": "korepetycje, kurs, szkolenie, nauka"},
    {"name": "Zdrowie i Uroda", "slug": "zdrowie-uroda", "icon": "heart", "color": "#F43F5E", "keywords": "masaż, fizjoterapia, dieta, trener"},
    {"name": "Inne", "slug": "inne", "icon": "dots", "color": "#71717A", "keywords": "inne, różne"},
]

SAMPLE_USERS = [
    {
        "email": "jan.kowalski@example.com",
        "password": "Test123!",
        "first_name": "Jan",
        "last_name": "Kowalski",
        "user_type": UserType.PRIVATE,
    },
    {
        "email": "anna.nowak@example.com",
        "password": "Test123!",
        "first_name": "Anna",
        "last_name": "Nowak",
        "user_type": UserType.BUSINESS,
        "company_name": "DigitalNowak Sp. z o.o.",
        "nip": "5213017228",
        "verification_status": VerificationStatus.VERIFIED,
    },
    {
        "email": "piotr.wisniewski@example.com",
        "password": "Test123!",
        "first_name": "Piotr",
        "last_name": "Wiśniewski",
        "user_type": UserType.BUSINESS,
        "company_name": "WebDev Studio",
        "nip": "7811903576",
        "verification_status": VerificationStatus.VERIFIED,
    },
    {
        "email": "maria.dabrowska@example.com",
        "password": "Test123!",
        "first_name": "Maria",
        "last_name": "Dąbrowska",
        "user_type": UserType.PREMIUM,
        "company_name": "MarketingPro Sp. z o.o.",
        "nip": "1234567890",
        "verification_status": VerificationStatus.VERIFIED,
    },
]

SAMPLE_ORDERS = [
    {
        "title": "Potrzebuję responsywnej strony internetowej dla firmy",
        "description": """Szukam wykonawcy do stworzenia nowoczesnej strony internetowej dla mojej firmy consultingowej.

Wymagania:
- Responsywny design (mobile-first)
- 5-7 podstron (główna, o nas, usługi, portfolio, kontakt)
- Formularz kontaktowy z walidacją
- Integracja z Google Analytics
- Podstawowe SEO
- CMS do samodzielnej edycji treści

Preferuję technologie: React lub Vue.js na frontendzie.
Termin realizacji: 3-4 tygodnie.""",
        "budget_min": 3000,
        "budget_max": 6000,
        "category_slug": "it-programowanie",
        "location_type": "remote",
        "urgency": "normal",
        "quality_score": 85,
    },
    {
        "title": "Logo i identyfikacja wizualna dla startupu",
        "description": """Poszukuję grafika do zaprojektowania logo i podstawowej identyfikacji wizualnej dla naszego startupu z branży fintech.

Zakres prac:
- Logo (wersja podstawowa + warianty)
- Dobór kolorystyki i typografii
- Wizytówki
- Szablon prezentacji PowerPoint
- Brand book (podstawowy)

Nasza firma zajmuje się płatnościami mobilnymi, więc szukamy czegoś nowoczesnego, ale też wzbudzającego zaufanie.""",
        "budget_min": 2000,
        "budget_max": 4000,
        "category_slug": "grafika-design",
        "location_type": "remote",
        "urgency": "high",
        "quality_score": 78,
    },
    {
        "title": "Tłumaczenie dokumentacji technicznej EN->PL",
        "description": """Potrzebuję przetłumaczyć dokumentację techniczną oprogramowania z angielskiego na polski.

Szczegóły:
- Około 50 stron dokumentacji
- Tematyka: API, integracje, specyfikacje techniczne
- Wymagana znajomość terminologii IT
- Format: Markdown lub DOCX

Termin: 2 tygodnie
Płatność: za stronę lub ryczałt""",
        "budget_min": 1500,
        "budget_max": 2500,
        "category_slug": "tlumaczenia",
        "location_type": "remote",
        "urgency": "normal",
        "quality_score": 72,
    },
    {
        "title": "Kampania Google Ads dla sklepu e-commerce",
        "description": """Szukam specjalisty od Google Ads do prowadzenia kampanii dla naszego sklepu internetowego z odzieżą.

Zakres:
- Audyt obecnych kampanii
- Strategia i setup nowych kampanii (Search, Shopping, Remarketing)
- Optymalizacja przez 3 miesiące
- Raportowanie co tydzień

Budżet reklamowy: 5000 PLN/mies (osobno od honorarium)
Oczekiwany ROAS: minimum 400%""",
        "budget_min": 2000,
        "budget_max": 3500,
        "category_slug": "marketing",
        "location_type": "remote",
        "urgency": "urgent",
        "quality_score": 88,
        "requires_verified": True,
    },
]


async def seed_categories(db: AsyncSession) -> dict[str, Category]:
    """Seed categories."""
    print("Seeding categories...")
    categories = {}
    
    for i, cat_data in enumerate(CATEGORIES):
        category = Category(
            id=uuid4(),
            name=cat_data["name"],
            slug=cat_data["slug"],
            icon=cat_data["icon"],
            color=cat_data["color"],
            keywords=cat_data["keywords"],
            sort_order=i,
            is_active=True,
        )
        db.add(category)
        categories[cat_data["slug"]] = category
    
    await db.commit()
    print(f"  ✓ Created {len(categories)} categories")
    return categories


async def seed_users(db: AsyncSession) -> list[User]:
    """Seed users."""
    print("Seeding users...")
    users = []
    
    for user_data in SAMPLE_USERS:
        user = User(
            id=uuid4(),
            email=user_data["email"],
            password_hash=get_password_hash(user_data["password"]),
            first_name=user_data["first_name"],
            last_name=user_data["last_name"],
            display_name=f"{user_data['first_name']} {user_data['last_name']}",
            user_type=user_data["user_type"],
            status=UserStatus.ACTIVE,
            verification_status=user_data.get("verification_status", VerificationStatus.NONE),
            company_name=user_data.get("company_name"),
            nip=user_data.get("nip"),
            rating_as_client=Decimal(str(random.uniform(4.0, 5.0))),
            rating_as_contractor=Decimal(str(random.uniform(4.0, 5.0))),
            reviews_count=random.randint(0, 20),
        )
        db.add(user)
        users.append(user)
    
    await db.commit()
    print(f"  ✓ Created {len(users)} users")
    return users


async def seed_orders(
    db: AsyncSession, 
    users: list[User], 
    categories: dict[str, Category]
) -> list[Order]:
    """Seed orders."""
    print("Seeding orders...")
    orders = []
    
    for order_data in SAMPLE_ORDERS:
        # Generate reference number
        year = datetime.now().strftime("%y")
        ref_num = f"{year}-{random.randint(100000, 999999)}"
        
        order = Order(
            id=uuid4(),
            reference_number=ref_num,
            client_id=random.choice(users[:2]).id,  # First 2 users as clients
            category_id=categories[order_data["category_slug"]].id,
            title=order_data["title"],
            description=order_data["description"],
            ai_summary=order_data["description"][:200] + "...",
            quality_score=order_data["quality_score"],
            budget_min=Decimal(str(order_data["budget_min"])),
            budget_max=Decimal(str(order_data["budget_max"])),
            budget_type="fixed",
            location_type=order_data["location_type"],
            urgency=order_data["urgency"],
            status=OrderStatus.PUBLISHED,
            published_at=datetime.utcnow() - timedelta(days=random.randint(1, 7)),
            expires_at=datetime.utcnow() + timedelta(days=30),
            requires_verified=order_data.get("requires_verified", False),
            views_count=random.randint(50, 500),
            offers_count=random.randint(0, 5),
        )
        db.add(order)
        orders.append(order)
    
    await db.commit()
    print(f"  ✓ Created {len(orders)} orders")
    return orders


async def seed_offers(db: AsyncSession, orders: list[Order], users: list[User]) -> list[Offer]:
    """Seed offers for orders."""
    print("Seeding offers...")
    offers = []
    
    contractors = users[2:]  # Last 2 users as contractors
    
    for order in orders[:2]:  # Add offers to first 2 orders
        for contractor in contractors:
            offer = Offer(
                id=uuid4(),
                order_id=order.id,
                contractor_id=contractor.id,
                message=f"""Dzień dobry!

Zapoznałem się z Państwa zleceniem i chętnie je zrealizuję. 
Mam doświadczenie w podobnych projektach i mogę zagwarantować wysoką jakość wykonania.

Proponuję realizację w {random.randint(1, 4)} tygodnie.

Pozdrawiam,
{contractor.display_name}""",
                proposed_price=Decimal(str(random.randint(
                    int(order.budget_min * 0.8),
                    int(order.budget_max * 1.1)
                ))),
                price_type="fixed",
                status=OfferStatus.PENDING,
                expires_at=datetime.utcnow() + timedelta(hours=72),
            )
            db.add(offer)
            offers.append(offer)
    
    await db.commit()
    print(f"  ✓ Created {len(offers)} offers")
    return offers


async def seed_db():
    """Main seed function."""
    print("\n" + "=" * 50)
    print("  Zlecenie.net Database Seeder")
    print("=" * 50 + "\n")
    
    async with AsyncSessionLocal() as db:
        try:
            # Seed in order
            categories = await seed_categories(db)
            users = await seed_users(db)
            orders = await seed_orders(db, users, categories)
            offers = await seed_offers(db, orders, users)
            
            print("\n" + "=" * 50)
            print("  ✅ Database seeded successfully!")
            print("=" * 50)
            print("\nTest accounts:")
            for user in SAMPLE_USERS:
                print(f"  • {user['email']} / {user['password']}")
            print()
            
        except Exception as e:
            print(f"\n❌ Error seeding database: {e}")
            await db.rollback()
            raise


if __name__ == "__main__":
    asyncio.run(seed_db())
