-- =====================================================
-- ZLECENIE.NET - Database Schema
-- Portal B2B/B2C z systemem escrow i weryfikacją firm
-- =====================================================

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For full-text search
CREATE EXTENSION IF NOT EXISTS "unaccent"; -- For Polish characters

-- =====================================================
-- ENUM TYPES
-- =====================================================

CREATE TYPE user_type AS ENUM ('private', 'business', 'premium');
CREATE TYPE user_status AS ENUM ('pending', 'active', 'suspended', 'banned');
CREATE TYPE verification_status AS ENUM ('none', 'pending', 'verified', 'rejected');

CREATE TYPE order_status AS ENUM (
    'draft',
    'published',
    'accepting_offers',
    'in_progress',
    'pending_approval',
    'completed',
    'disputed',
    'cancelled',
    'expired'
);

CREATE TYPE offer_status AS ENUM (
    'pending',
    'accepted',
    'rejected',
    'withdrawn',
    'expired'
);

CREATE TYPE escrow_status AS ENUM (
    'pending',
    'funded',
    'partial_release',
    'released',
    'refunded',
    'disputed'
);

CREATE TYPE milestone_status AS ENUM (
    'pending',
    'in_progress',
    'submitted',
    'approved',
    'revision_requested',
    'disputed'
);

CREATE TYPE dispute_status AS ENUM (
    'opened',
    'negotiation',
    'mediation',
    'arbitration',
    'resolved',
    'escalated'
);

CREATE TYPE payment_status AS ENUM (
    'pending',
    'processing',
    'completed',
    'failed',
    'refunded'
);

CREATE TYPE notification_type AS ENUM (
    'order_new',
    'offer_received',
    'offer_accepted',
    'milestone_completed',
    'payment_received',
    'dispute_opened',
    'message_new',
    'system'
);

-- =====================================================
-- USERS & AUTHENTICATION
-- =====================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    phone_verified BOOLEAN DEFAULT FALSE,
    
    -- Profile
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    display_name VARCHAR(200),
    avatar_url VARCHAR(500),
    bio TEXT,
    
    -- Type & Status
    user_type user_type DEFAULT 'private',
    status user_status DEFAULT 'pending',
    verification_status verification_status DEFAULT 'none',
    
    -- Business Info (for verified businesses)
    company_name VARCHAR(300),
    nip VARCHAR(13),
    regon VARCHAR(14),
    krs VARCHAR(10),
    company_address TEXT,
    company_city VARCHAR(100),
    company_postal_code VARCHAR(10),
    
    -- Settings
    email_notifications BOOLEAN DEFAULT TRUE,
    sms_notifications BOOLEAN DEFAULT FALSE,
    preferred_contact VARCHAR(20) DEFAULT 'email',
    
    -- Stats
    orders_created INTEGER DEFAULT 0,
    orders_completed INTEGER DEFAULT 0,
    offers_made INTEGER DEFAULT 0,
    offers_accepted INTEGER DEFAULT 0,
    total_earned DECIMAL(12, 2) DEFAULT 0,
    total_spent DECIMAL(12, 2) DEFAULT 0,
    rating_as_client DECIMAL(3, 2) DEFAULT 0,
    rating_as_contractor DECIMAL(3, 2) DEFAULT 0,
    reviews_count INTEGER DEFAULT 0,
    
    -- Security
    last_login_at TIMESTAMP WITH TIME ZONE,
    last_login_ip VARCHAR(45),
    failed_login_attempts INTEGER DEFAULT 0,
    locked_until TIMESTAMP WITH TIME ZONE,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    email_verified_at TIMESTAMP WITH TIME ZONE,
    deleted_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_nip ON users(nip) WHERE nip IS NOT NULL;
CREATE INDEX idx_users_status ON users(status);
CREATE INDEX idx_users_type ON users(user_type);
CREATE INDEX idx_users_verification ON users(verification_status);

-- =====================================================
-- CATEGORIES
-- =====================================================

CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    parent_id UUID REFERENCES categories(id),
    name VARCHAR(200) NOT NULL,
    slug VARCHAR(200) UNIQUE NOT NULL,
    description TEXT,
    icon VARCHAR(50),
    color VARCHAR(7),
    
    -- AI categorization
    keywords TEXT[], -- Keywords for AI matching
    embedding VECTOR(1536), -- OpenAI embedding for semantic search
    
    -- Stats
    orders_count INTEGER DEFAULT 0,
    active_orders INTEGER DEFAULT 0,
    avg_price DECIMAL(10, 2),
    
    -- Order
    sort_order INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_categories_parent ON categories(parent_id);
CREATE INDEX idx_categories_slug ON categories(slug);
CREATE INDEX idx_categories_active ON categories(is_active);

-- =====================================================
-- ORDERS (ZLECENIA)
-- =====================================================

CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    reference_number VARCHAR(20) UNIQUE NOT NULL,
    
    -- Creator
    client_id UUID NOT NULL REFERENCES users(id),
    
    -- Content
    title VARCHAR(300) NOT NULL,
    description TEXT NOT NULL,
    requirements TEXT,
    
    -- AI-generated
    ai_summary TEXT,
    ai_category_suggestion UUID REFERENCES categories(id),
    ai_price_suggestion DECIMAL(10, 2),
    quality_score INTEGER DEFAULT 0, -- 0-100
    
    -- Category
    category_id UUID REFERENCES categories(id),
    subcategory_id UUID REFERENCES categories(id),
    
    -- Pricing
    budget_min DECIMAL(10, 2),
    budget_max DECIMAL(10, 2),
    budget_type VARCHAR(20) DEFAULT 'fixed', -- fixed, hourly, negotiable
    currency VARCHAR(3) DEFAULT 'PLN',
    
    -- Location
    location_type VARCHAR(20) DEFAULT 'remote', -- remote, onsite, hybrid
    address TEXT,
    city VARCHAR(100),
    postal_code VARCHAR(10),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    radius_km INTEGER,
    
    -- Timing
    deadline DATE,
    start_date DATE,
    estimated_duration VARCHAR(50),
    urgency VARCHAR(20) DEFAULT 'normal', -- low, normal, high, urgent
    
    -- Status
    status order_status DEFAULT 'draft',
    published_at TIMESTAMP WITH TIME ZONE,
    expires_at TIMESTAMP WITH TIME ZONE,
    
    -- Requirements
    requires_business BOOLEAN DEFAULT FALSE,
    requires_verified BOOLEAN DEFAULT FALSE,
    min_rating DECIMAL(3, 2),
    
    -- Attachments count (actual files in separate table)
    attachments_count INTEGER DEFAULT 0,
    
    -- Stats
    views_count INTEGER DEFAULT 0,
    offers_count INTEGER DEFAULT 0,
    
    -- Accepted offer
    accepted_offer_id UUID,
    contractor_id UUID REFERENCES users(id),
    
    -- Escrow
    escrow_amount DECIMAL(10, 2),
    escrow_status escrow_status,
    
    -- Completion
    completed_at TIMESTAMP WITH TIME ZONE,
    cancelled_at TIMESTAMP WITH TIME ZONE,
    cancellation_reason TEXT,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Add foreign key for accepted_offer_id after offers table is created
-- ALTER TABLE orders ADD CONSTRAINT fk_accepted_offer FOREIGN KEY (accepted_offer_id) REFERENCES offers(id);

CREATE INDEX idx_orders_client ON orders(client_id);
CREATE INDEX idx_orders_contractor ON orders(contractor_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_category ON orders(category_id);
CREATE INDEX idx_orders_city ON orders(city);
CREATE INDEX idx_orders_published ON orders(published_at) WHERE status = 'published';
CREATE INDEX idx_orders_budget ON orders(budget_min, budget_max);
CREATE INDEX idx_orders_quality ON orders(quality_score) WHERE status = 'published';
CREATE INDEX idx_orders_reference ON orders(reference_number);

-- Full-text search
CREATE INDEX idx_orders_search ON orders USING GIN (
    to_tsvector('polish', coalesce(title, '') || ' ' || coalesce(description, ''))
);

-- =====================================================
-- ORDER QUESTIONS (AI-driven form)
-- =====================================================

CREATE TABLE order_questions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    
    question TEXT NOT NULL,
    answer TEXT,
    question_type VARCHAR(20) DEFAULT 'text', -- text, choice, date, number, file
    options JSONB, -- For choice questions
    is_required BOOLEAN DEFAULT FALSE,
    sort_order INTEGER DEFAULT 0,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_order_questions_order ON order_questions(order_id);

-- =====================================================
-- OFFERS (OFERTY)
-- =====================================================

CREATE TABLE offers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    contractor_id UUID NOT NULL REFERENCES users(id),
    
    -- Content
    message TEXT NOT NULL,
    proposed_price DECIMAL(10, 2) NOT NULL,
    price_type VARCHAR(20) DEFAULT 'fixed', -- fixed, hourly
    currency VARCHAR(3) DEFAULT 'PLN',
    
    -- Timeline
    proposed_start_date DATE,
    proposed_duration VARCHAR(50),
    proposed_deadline DATE,
    
    -- Status
    status offer_status DEFAULT 'pending',
    
    -- Milestones proposal
    milestones JSONB, -- Array of {title, description, amount, estimated_days}
    
    -- Attachments
    attachments_count INTEGER DEFAULT 0,
    
    -- Response from client
    client_response TEXT,
    responded_at TIMESTAMP WITH TIME ZONE,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE
);

-- Now add the foreign key constraint
ALTER TABLE orders ADD CONSTRAINT fk_accepted_offer 
    FOREIGN KEY (accepted_offer_id) REFERENCES offers(id);

CREATE INDEX idx_offers_order ON offers(order_id);
CREATE INDEX idx_offers_contractor ON offers(contractor_id);
CREATE INDEX idx_offers_status ON offers(status);

-- =====================================================
-- CONTRACTS (UMOWY)
-- =====================================================

CREATE TABLE contracts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES orders(id),
    offer_id UUID NOT NULL REFERENCES offers(id),
    
    client_id UUID NOT NULL REFERENCES users(id),
    contractor_id UUID NOT NULL REFERENCES users(id),
    
    -- Terms
    total_amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'PLN',
    payment_terms TEXT,
    scope_of_work TEXT,
    
    -- Legal
    contract_number VARCHAR(50) UNIQUE,
    signed_by_client_at TIMESTAMP WITH TIME ZONE,
    signed_by_contractor_at TIMESTAMP WITH TIME ZONE,
    contract_pdf_url VARCHAR(500),
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    terminated_at TIMESTAMP WITH TIME ZONE,
    termination_reason TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_contracts_order ON contracts(order_id);
CREATE INDEX idx_contracts_client ON contracts(client_id);
CREATE INDEX idx_contracts_contractor ON contracts(contractor_id);

-- =====================================================
-- MILESTONES (ETAPY)
-- =====================================================

CREATE TABLE milestones (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    contract_id UUID NOT NULL REFERENCES contracts(id) ON DELETE CASCADE,
    order_id UUID NOT NULL REFERENCES orders(id),
    
    -- Content
    title VARCHAR(200) NOT NULL,
    description TEXT,
    sort_order INTEGER DEFAULT 0,
    
    -- Financials
    amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'PLN',
    
    -- Status
    status milestone_status DEFAULT 'pending',
    
    -- Dates
    estimated_start DATE,
    estimated_end DATE,
    actual_start DATE,
    actual_end DATE,
    due_date DATE,
    
    -- Approval
    submitted_at TIMESTAMP WITH TIME ZONE,
    approved_at TIMESTAMP WITH TIME ZONE,
    approved_by UUID REFERENCES users(id),
    revision_notes TEXT,
    
    -- Escrow
    escrow_funded BOOLEAN DEFAULT FALSE,
    escrow_released BOOLEAN DEFAULT FALSE,
    released_at TIMESTAMP WITH TIME ZONE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_milestones_contract ON milestones(contract_id);
CREATE INDEX idx_milestones_order ON milestones(order_id);
CREATE INDEX idx_milestones_status ON milestones(status);

-- =====================================================
-- ESCROW TRANSACTIONS
-- =====================================================

CREATE TABLE escrow_transactions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES orders(id),
    milestone_id UUID REFERENCES milestones(id),
    
    -- Parties
    payer_id UUID NOT NULL REFERENCES users(id),
    payee_id UUID NOT NULL REFERENCES users(id),
    
    -- Amount
    amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'PLN',
    platform_fee DECIMAL(10, 2) DEFAULT 0,
    
    -- Status
    status escrow_status DEFAULT 'pending',
    
    -- Payment provider
    payment_provider VARCHAR(50), -- stripe, przelewy24, payu
    payment_intent_id VARCHAR(200),
    payment_method VARCHAR(50),
    
    -- Dates
    funded_at TIMESTAMP WITH TIME ZONE,
    released_at TIMESTAMP WITH TIME ZONE,
    refunded_at TIMESTAMP WITH TIME ZONE,
    
    -- Metadata
    notes TEXT,
    metadata JSONB,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_escrow_order ON escrow_transactions(order_id);
CREATE INDEX idx_escrow_milestone ON escrow_transactions(milestone_id);
CREATE INDEX idx_escrow_payer ON escrow_transactions(payer_id);
CREATE INDEX idx_escrow_payee ON escrow_transactions(payee_id);
CREATE INDEX idx_escrow_status ON escrow_transactions(status);

-- =====================================================
-- DISPUTES
-- =====================================================

CREATE TABLE disputes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES orders(id),
    contract_id UUID REFERENCES contracts(id),
    milestone_id UUID REFERENCES milestones(id),
    
    -- Parties
    opened_by UUID NOT NULL REFERENCES users(id),
    against_user UUID NOT NULL REFERENCES users(id),
    
    -- Content
    reason VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    desired_resolution TEXT,
    
    -- Status
    status dispute_status DEFAULT 'opened',
    
    -- Resolution
    resolved_at TIMESTAMP WITH TIME ZONE,
    resolution TEXT,
    resolution_type VARCHAR(50), -- full_refund, partial_refund, release_to_contractor, split
    resolved_by UUID REFERENCES users(id),
    
    -- Escrow affected
    amount_disputed DECIMAL(10, 2),
    amount_to_client DECIMAL(10, 2),
    amount_to_contractor DECIMAL(10, 2),
    
    -- Timeline
    negotiation_deadline TIMESTAMP WITH TIME ZONE,
    mediation_deadline TIMESTAMP WITH TIME ZONE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_disputes_order ON disputes(order_id);
CREATE INDEX idx_disputes_opened_by ON disputes(opened_by);
CREATE INDEX idx_disputes_status ON disputes(status);

-- =====================================================
-- MESSAGES
-- =====================================================

CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID REFERENCES orders(id),
    contract_id UUID REFERENCES contracts(id),
    dispute_id UUID REFERENCES disputes(id),
    
    sender_id UUID NOT NULL REFERENCES users(id),
    recipient_id UUID NOT NULL REFERENCES users(id),
    
    -- Content
    content TEXT NOT NULL,
    content_type VARCHAR(20) DEFAULT 'text', -- text, file, system
    
    -- Attachments
    attachments JSONB, -- Array of {filename, url, size, type}
    
    -- Status
    read_at TIMESTAMP WITH TIME ZONE,
    deleted_by_sender BOOLEAN DEFAULT FALSE,
    deleted_by_recipient BOOLEAN DEFAULT FALSE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_messages_order ON messages(order_id);
CREATE INDEX idx_messages_sender ON messages(sender_id);
CREATE INDEX idx_messages_recipient ON messages(recipient_id);
CREATE INDEX idx_messages_unread ON messages(recipient_id, read_at) WHERE read_at IS NULL;

-- =====================================================
-- REVIEWS
-- =====================================================

CREATE TABLE reviews (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES orders(id),
    contract_id UUID REFERENCES contracts(id),
    
    reviewer_id UUID NOT NULL REFERENCES users(id),
    reviewed_user_id UUID NOT NULL REFERENCES users(id),
    
    -- Type
    review_type VARCHAR(20) NOT NULL, -- as_client, as_contractor
    
    -- Ratings
    overall_rating INTEGER NOT NULL CHECK (overall_rating BETWEEN 1 AND 5),
    communication_rating INTEGER CHECK (communication_rating BETWEEN 1 AND 5),
    quality_rating INTEGER CHECK (quality_rating BETWEEN 1 AND 5),
    timeliness_rating INTEGER CHECK (timeliness_rating BETWEEN 1 AND 5),
    professionalism_rating INTEGER CHECK (professionalism_rating BETWEEN 1 AND 5),
    
    -- Content
    title VARCHAR(200),
    content TEXT,
    
    -- Response
    response TEXT,
    response_at TIMESTAMP WITH TIME ZONE,
    
    -- Moderation
    is_visible BOOLEAN DEFAULT TRUE,
    flagged BOOLEAN DEFAULT FALSE,
    flagged_reason TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_reviews_order ON reviews(order_id);
CREATE INDEX idx_reviews_reviewer ON reviews(reviewer_id);
CREATE INDEX idx_reviews_reviewed ON reviews(reviewed_user_id);
CREATE INDEX idx_reviews_visible ON reviews(is_visible);

-- =====================================================
-- NOTIFICATIONS
-- =====================================================

CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id),
    
    type notification_type NOT NULL,
    title VARCHAR(200) NOT NULL,
    content TEXT,
    
    -- Related entities
    order_id UUID REFERENCES orders(id),
    offer_id UUID REFERENCES offers(id),
    message_id UUID REFERENCES messages(id),
    
    -- Status
    read_at TIMESTAMP WITH TIME ZONE,
    clicked_at TIMESTAMP WITH TIME ZONE,
    
    -- Delivery
    email_sent BOOLEAN DEFAULT FALSE,
    email_sent_at TIMESTAMP WITH TIME ZONE,
    push_sent BOOLEAN DEFAULT FALSE,
    
    -- Action
    action_url VARCHAR(500),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_notifications_user ON notifications(user_id);
CREATE INDEX idx_notifications_unread ON notifications(user_id, read_at) WHERE read_at IS NULL;
CREATE INDEX idx_notifications_type ON notifications(type);

-- =====================================================
-- ATTACHMENTS
-- =====================================================

CREATE TABLE attachments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Parent entity
    order_id UUID REFERENCES orders(id) ON DELETE CASCADE,
    offer_id UUID REFERENCES offers(id) ON DELETE CASCADE,
    message_id UUID REFERENCES messages(id) ON DELETE CASCADE,
    milestone_id UUID REFERENCES milestones(id) ON DELETE CASCADE,
    
    -- Uploader
    uploaded_by UUID NOT NULL REFERENCES users(id),
    
    -- File info
    filename VARCHAR(300) NOT NULL,
    original_filename VARCHAR(300) NOT NULL,
    file_type VARCHAR(100),
    file_size INTEGER,
    mime_type VARCHAR(100),
    
    -- Storage
    storage_provider VARCHAR(50) DEFAULT 'local', -- local, s3, gcs
    storage_path VARCHAR(500) NOT NULL,
    public_url VARCHAR(500),
    
    -- Metadata
    metadata JSONB,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_attachments_order ON attachments(order_id);
CREATE INDEX idx_attachments_offer ON attachments(offer_id);
CREATE INDEX idx_attachments_message ON attachments(message_id);

-- =====================================================
-- PAYMENTS
-- =====================================================

CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    user_id UUID NOT NULL REFERENCES users(id),
    escrow_transaction_id UUID REFERENCES escrow_transactions(id),
    
    -- Amount
    amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'PLN',
    
    -- Type
    payment_type VARCHAR(50) NOT NULL, -- escrow_fund, escrow_release, subscription, fee
    
    -- Provider
    provider VARCHAR(50) NOT NULL, -- stripe, przelewy24, payu, bank_transfer
    provider_payment_id VARCHAR(200),
    provider_status VARCHAR(50),
    
    -- Status
    status payment_status DEFAULT 'pending',
    
    -- Metadata
    metadata JSONB,
    error_message TEXT,
    
    -- Dates
    initiated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    failed_at TIMESTAMP WITH TIME ZONE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_payments_user ON payments(user_id);
CREATE INDEX idx_payments_status ON payments(status);
CREATE INDEX idx_payments_provider ON payments(provider, provider_payment_id);

-- =====================================================
-- SUBSCRIPTIONS
-- =====================================================

CREATE TABLE subscriptions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id),
    
    -- Plan
    plan_type VARCHAR(50) NOT NULL, -- free, pro, business
    
    -- Status
    status VARCHAR(50) DEFAULT 'active', -- active, cancelled, expired, past_due
    
    -- Billing
    price_monthly DECIMAL(10, 2),
    currency VARCHAR(3) DEFAULT 'PLN',
    commission_rate DECIMAL(5, 4), -- e.g., 0.12 for 12%
    
    -- Provider
    stripe_subscription_id VARCHAR(200),
    stripe_customer_id VARCHAR(200),
    
    -- Dates
    current_period_start TIMESTAMP WITH TIME ZONE,
    current_period_end TIMESTAMP WITH TIME ZONE,
    cancelled_at TIMESTAMP WITH TIME ZONE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_subscriptions_user ON subscriptions(user_id);
CREATE INDEX idx_subscriptions_status ON subscriptions(status);

-- =====================================================
-- VERIFICATION REQUESTS
-- =====================================================

CREATE TABLE verification_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id),
    
    -- Type
    verification_type VARCHAR(50) NOT NULL, -- business, identity, premium
    
    -- Business verification
    nip VARCHAR(13),
    regon VARCHAR(14),
    krs VARCHAR(10),
    company_name VARCHAR(300),
    
    -- Documents
    documents JSONB, -- Array of document URLs
    
    -- Status
    status verification_status DEFAULT 'pending',
    
    -- Review
    reviewed_by UUID REFERENCES users(id),
    reviewed_at TIMESTAMP WITH TIME ZONE,
    rejection_reason TEXT,
    
    -- API verification results
    regon_api_response JSONB,
    krs_api_response JSONB,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_verification_user ON verification_requests(user_id);
CREATE INDEX idx_verification_status ON verification_requests(status);

-- =====================================================
-- ACTIVITY LOG
-- =====================================================

CREATE TABLE activity_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id),
    
    -- Action
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(50),
    entity_id UUID,
    
    -- Details
    details JSONB,
    ip_address VARCHAR(45),
    user_agent TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_activity_user ON activity_log(user_id);
CREATE INDEX idx_activity_action ON activity_log(action);
CREATE INDEX idx_activity_entity ON activity_log(entity_type, entity_id);
CREATE INDEX idx_activity_created ON activity_log(created_at);

-- =====================================================
-- SAVED SEARCHES & FAVORITES
-- =====================================================

CREATE TABLE saved_searches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id),
    
    name VARCHAR(100),
    filters JSONB NOT NULL,
    
    -- Notifications
    notify_new_matches BOOLEAN DEFAULT FALSE,
    last_notified_at TIMESTAMP WITH TIME ZONE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE favorites (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id),
    order_id UUID REFERENCES orders(id) ON DELETE CASCADE,
    contractor_id UUID REFERENCES users(id),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(user_id, order_id),
    UNIQUE(user_id, contractor_id)
);

-- =====================================================
-- INITIAL DATA - CATEGORIES
-- =====================================================

INSERT INTO categories (name, slug, icon, color, keywords, sort_order) VALUES
('IT i Programowanie', 'it-programowanie', 'code', '#3B82F6', ARRAY['programowanie', 'strona', 'aplikacja', 'software', 'kod', 'developer', 'frontend', 'backend'], 1),
('Marketing i Reklama', 'marketing-reklama', 'megaphone', '#EC4899', ARRAY['marketing', 'reklama', 'seo', 'social media', 'kampania', 'facebook', 'google ads'], 2),
('Grafika i Design', 'grafika-design', 'palette', '#8B5CF6', ARRAY['logo', 'grafika', 'projekt', 'design', 'ulotka', 'wizytówka', 'branding'], 3),
('Tłumaczenia', 'tlumaczenia', 'languages', '#10B981', ARRAY['tłumaczenie', 'angielski', 'niemiecki', 'przekład', 'lokalizacja'], 4),
('Pisanie i Copywriting', 'pisanie-copywriting', 'pencil', '#F59E0B', ARRAY['tekst', 'artykuł', 'blog', 'copywriting', 'treść', 'content'], 5),
('Wideo i Animacja', 'wideo-animacja', 'video', '#EF4444', ARRAY['wideo', 'montaż', 'animacja', 'film', 'youtube', 'edycja'], 6),
('Audio i Muzyka', 'audio-muzyka', 'music', '#6366F1', ARRAY['audio', 'muzyka', 'podcast', 'voice over', 'nagranie', 'mixing'], 7),
('Usługi Biznesowe', 'uslugi-biznesowe', 'briefcase', '#0EA5E9', ARRAY['księgowość', 'prawnik', 'konsulting', 'biznes', 'firma', 'doradztwo'], 8),
('Naprawy i Serwis', 'naprawy-serwis', 'wrench', '#F97316', ARRAY['naprawa', 'serwis', 'telefon', 'komputer', 'sprzęt', 'RTV', 'AGD'], 9),
('Dom i Ogród', 'dom-ogrod', 'home', '#22C55E', ARRAY['remont', 'malowanie', 'hydraulik', 'elektryk', 'ogród', 'sprzątanie'], 10),
('Transport i Przeprowadzki', 'transport-przeprowadzki', 'truck', '#64748B', ARRAY['transport', 'przeprowadzka', 'kurier', 'dostawa', 'przewóz'], 11),
('Edukacja i Szkolenia', 'edukacja-szkolenia', 'graduation-cap', '#A855F7', ARRAY['kurs', 'szkolenie', 'korepetycje', 'nauka', 'lekcje', 'mentor'], 12),
('Zdrowie i Uroda', 'zdrowie-uroda', 'heart', '#F43F5E', ARRAY['masaż', 'fryzjer', 'kosmetyczka', 'trener', 'dietetyk', 'fizjoterapeuta'], 13),
('Eventy i Organizacja', 'eventy-organizacja', 'calendar', '#14B8A6', ARRAY['event', 'wesele', 'impreza', 'fotograf', 'DJ', 'catering', 'organizacja'], 14);

-- =====================================================
-- FUNCTIONS & TRIGGERS
-- =====================================================

-- Update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply to all tables with updated_at
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_orders_updated_at BEFORE UPDATE ON orders 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_offers_updated_at BEFORE UPDATE ON offers 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_contracts_updated_at BEFORE UPDATE ON contracts 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_milestones_updated_at BEFORE UPDATE ON milestones 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_disputes_updated_at BEFORE UPDATE ON disputes 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_reviews_updated_at BEFORE UPDATE ON reviews 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Generate reference number for orders
CREATE OR REPLACE FUNCTION generate_order_reference()
RETURNS TRIGGER AS $$
DECLARE
    year_prefix VARCHAR(2);
    sequence_num INTEGER;
BEGIN
    year_prefix := TO_CHAR(NOW(), 'YY');
    SELECT COALESCE(MAX(CAST(SUBSTRING(reference_number FROM 4) AS INTEGER)), 0) + 1
    INTO sequence_num
    FROM orders
    WHERE reference_number LIKE year_prefix || '-%';
    
    NEW.reference_number := year_prefix || '-' || LPAD(sequence_num::TEXT, 6, '0');
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER generate_order_reference_trigger
    BEFORE INSERT ON orders
    FOR EACH ROW
    WHEN (NEW.reference_number IS NULL)
    EXECUTE FUNCTION generate_order_reference();

-- Update user stats on order completion
CREATE OR REPLACE FUNCTION update_user_stats_on_order_complete()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'completed' AND OLD.status != 'completed' THEN
        -- Update client stats
        UPDATE users SET
            orders_completed = orders_completed + 1,
            total_spent = total_spent + COALESCE(NEW.escrow_amount, 0)
        WHERE id = NEW.client_id;
        
        -- Update contractor stats
        IF NEW.contractor_id IS NOT NULL THEN
            UPDATE users SET
                offers_accepted = offers_accepted + 1,
                total_earned = total_earned + COALESCE(NEW.escrow_amount, 0)
            WHERE id = NEW.contractor_id;
        END IF;
    END IF;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_user_stats_trigger
    AFTER UPDATE ON orders
    FOR EACH ROW
    EXECUTE FUNCTION update_user_stats_on_order_complete();

-- =====================================================
-- VIEWS
-- =====================================================

CREATE VIEW v_active_orders AS
SELECT 
    o.*,
    u.display_name as client_name,
    u.rating_as_client,
    u.user_type as client_type,
    u.verification_status as client_verified,
    c.name as category_name,
    c.slug as category_slug,
    c.icon as category_icon,
    c.color as category_color
FROM orders o
JOIN users u ON o.client_id = u.id
LEFT JOIN categories c ON o.category_id = c.id
WHERE o.status IN ('published', 'accepting_offers')
AND (o.expires_at IS NULL OR o.expires_at > NOW());

CREATE VIEW v_user_dashboard_stats AS
SELECT 
    u.id as user_id,
    COUNT(DISTINCT o.id) FILTER (WHERE o.client_id = u.id) as total_orders_created,
    COUNT(DISTINCT o.id) FILTER (WHERE o.contractor_id = u.id) as total_orders_received,
    COUNT(DISTINCT o.id) FILTER (WHERE o.client_id = u.id AND o.status = 'completed') as orders_completed_as_client,
    COUNT(DISTINCT o.id) FILTER (WHERE o.contractor_id = u.id AND o.status = 'completed') as orders_completed_as_contractor,
    COALESCE(SUM(o.escrow_amount) FILTER (WHERE o.contractor_id = u.id AND o.status = 'completed'), 0) as total_earned,
    COALESCE(SUM(o.escrow_amount) FILTER (WHERE o.client_id = u.id AND o.status = 'completed'), 0) as total_spent,
    COUNT(DISTINCT off.id) FILTER (WHERE off.contractor_id = u.id) as total_offers_made,
    COUNT(DISTINCT off.id) FILTER (WHERE off.contractor_id = u.id AND off.status = 'accepted') as offers_accepted
FROM users u
LEFT JOIN orders o ON o.client_id = u.id OR o.contractor_id = u.id
LEFT JOIN offers off ON off.contractor_id = u.id
GROUP BY u.id;

-- =====================================================
-- SAMPLE DATA (for development)
-- =====================================================

-- Create test users (password: Test123!)
INSERT INTO users (email, password_hash, first_name, last_name, display_name, user_type, status, verification_status, company_name, nip) VALUES
('klient@test.pl', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4PdMQrC3hYnLV.7a', 'Jan', 'Kowalski', 'Jan Kowalski', 'business', 'active', 'verified', 'Kowalski IT Sp. z o.o.', '1234567890'),
('wykonawca@test.pl', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4PdMQrC3hYnLV.7a', 'Anna', 'Nowak', 'Anna Nowak - Web Developer', 'business', 'active', 'verified', 'WebDev Studio', '0987654321'),
('prywatny@test.pl', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4PdMQrC3hYnLV.7a', 'Piotr', 'Wiśniewski', 'Piotr W.', 'private', 'active', 'none', NULL, NULL);

COMMIT;
