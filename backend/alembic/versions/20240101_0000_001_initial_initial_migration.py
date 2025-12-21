"""Initial migration - create all tables

Revision ID: 001_initial
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all initial tables."""
    
    # Create ENUM types
    op.execute("CREATE TYPE user_type AS ENUM ('private', 'business', 'premium')")
    op.execute("CREATE TYPE user_status AS ENUM ('pending', 'active', 'suspended', 'banned')")
    op.execute("CREATE TYPE verification_status AS ENUM ('none', 'pending', 'verified', 'rejected')")
    op.execute("CREATE TYPE order_status AS ENUM ('draft', 'published', 'accepting_offers', 'in_progress', 'pending_approval', 'completed', 'disputed', 'cancelled', 'expired')")
    op.execute("CREATE TYPE escrow_status AS ENUM ('none', 'pending', 'funded', 'partial', 'released', 'refunded', 'disputed')")
    op.execute("CREATE TYPE offer_status AS ENUM ('pending', 'accepted', 'rejected', 'withdrawn', 'expired')")
    op.execute("CREATE TYPE milestone_status AS ENUM ('pending', 'in_progress', 'submitted', 'approved', 'revision_requested', 'disputed')")
    op.execute("CREATE TYPE dispute_status AS ENUM ('open', 'mediation', 'arbitration', 'resolved', 'closed')")
    op.execute("CREATE TYPE payment_status AS ENUM ('pending', 'processing', 'completed', 'failed', 'refunded')")
    op.execute("CREATE TYPE notification_type AS ENUM ('email', 'push', 'sms', 'in_app')")
    
    # Users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('email', sa.String(255), unique=True, nullable=False, index=True),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('phone', sa.String(20)),
        sa.Column('phone_verified', sa.Boolean, server_default='false'),
        sa.Column('first_name', sa.String(100)),
        sa.Column('last_name', sa.String(100)),
        sa.Column('display_name', sa.String(200)),
        sa.Column('avatar_url', sa.String(500)),
        sa.Column('bio', sa.Text),
        sa.Column('user_type', postgresql.ENUM('private', 'business', 'premium', name='user_type', create_type=False), nullable=False, server_default='private'),
        sa.Column('status', postgresql.ENUM('pending', 'active', 'suspended', 'banned', name='user_status', create_type=False), nullable=False, server_default='active'),
        sa.Column('verification_status', postgresql.ENUM('none', 'pending', 'verified', 'rejected', name='verification_status', create_type=False), nullable=False, server_default='none'),
        sa.Column('company_name', sa.String(300)),
        sa.Column('nip', sa.String(13)),
        sa.Column('regon', sa.String(14)),
        sa.Column('krs', sa.String(10)),
        sa.Column('company_address', sa.Text),
        sa.Column('company_city', sa.String(100)),
        sa.Column('company_postal_code', sa.String(10)),
        sa.Column('email_notifications', sa.Boolean, server_default='true'),
        sa.Column('sms_notifications', sa.Boolean, server_default='false'),
        sa.Column('preferred_contact', sa.String(20), server_default="'email'"),
        sa.Column('orders_created', sa.Integer, server_default='0'),
        sa.Column('orders_completed', sa.Integer, server_default='0'),
        sa.Column('offers_made', sa.Integer, server_default='0'),
        sa.Column('offers_accepted', sa.Integer, server_default='0'),
        sa.Column('total_earned', sa.Numeric(12, 2), server_default='0'),
        sa.Column('total_spent', sa.Numeric(12, 2), server_default='0'),
        sa.Column('rating_as_client', sa.Numeric(3, 2), server_default='0'),
        sa.Column('rating_as_contractor', sa.Numeric(3, 2), server_default='0'),
        sa.Column('reviews_count', sa.Integer, server_default='0'),
        sa.Column('last_login_at', sa.DateTime(timezone=True)),
        sa.Column('last_login_ip', sa.String(45)),
        sa.Column('failed_login_attempts', sa.Integer, server_default='0'),
        sa.Column('locked_until', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('email_verified_at', sa.DateTime(timezone=True)),
        sa.Column('deleted_at', sa.DateTime(timezone=True)),
    )
    
    # Categories table
    op.create_table(
        'categories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('slug', sa.String(100), unique=True, nullable=False, index=True),
        sa.Column('description', sa.Text),
        sa.Column('icon', sa.String(50)),
        sa.Column('color', sa.String(7)),
        sa.Column('parent_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('categories.id')),
        sa.Column('sort_order', sa.Integer, server_default='0'),
        sa.Column('is_active', sa.Boolean, server_default='true'),
        sa.Column('keywords', sa.Text),
        sa.Column('orders_count', sa.Integer, server_default='0'),
        sa.Column('active_orders', sa.Integer, server_default='0'),
        sa.Column('avg_price', sa.Numeric(10, 2)),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
    )
    
    # Orders table
    op.create_table(
        'orders',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('reference_number', sa.String(20), unique=True, index=True),
        sa.Column('client_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('contractor_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), index=True),
        sa.Column('category_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('categories.id'), index=True),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text, nullable=False),
        sa.Column('requirements', sa.Text),
        sa.Column('ai_summary', sa.String(500)),
        sa.Column('quality_score', sa.Integer, server_default='0'),
        sa.Column('budget_min', sa.Numeric(12, 2)),
        sa.Column('budget_max', sa.Numeric(12, 2)),
        sa.Column('budget_type', sa.String(20), server_default="'fixed'"),
        sa.Column('currency', sa.String(3), server_default="'PLN'"),
        sa.Column('location_type', sa.String(20), server_default="'remote'"),
        sa.Column('city', sa.String(100)),
        sa.Column('address', sa.String(500)),
        sa.Column('latitude', sa.Numeric(10, 7)),
        sa.Column('longitude', sa.Numeric(10, 7)),
        sa.Column('deadline', sa.Date),
        sa.Column('start_date', sa.Date),
        sa.Column('estimated_duration', sa.String(100)),
        sa.Column('urgency', sa.String(20), server_default="'normal'"),
        sa.Column('status', postgresql.ENUM('draft', 'published', 'accepting_offers', 'in_progress', 'pending_approval', 'completed', 'disputed', 'cancelled', 'expired', name='order_status', create_type=False), nullable=False, server_default='draft', index=True),
        sa.Column('escrow_status', postgresql.ENUM('none', 'pending', 'funded', 'partial', 'released', 'refunded', 'disputed', name='escrow_status', create_type=False), server_default='none'),
        sa.Column('escrow_amount', sa.Numeric(12, 2), server_default='0'),
        sa.Column('final_price', sa.Numeric(12, 2)),
        sa.Column('platform_fee', sa.Numeric(12, 2)),
        sa.Column('published_at', sa.DateTime),
        sa.Column('expires_at', sa.DateTime),
        sa.Column('started_at', sa.DateTime),
        sa.Column('completed_at', sa.DateTime),
        sa.Column('cancelled_at', sa.DateTime),
        sa.Column('cancellation_reason', sa.Text),
        sa.Column('requires_business', sa.Boolean, server_default='false'),
        sa.Column('requires_verified', sa.Boolean, server_default='false'),
        sa.Column('views_count', sa.Integer, server_default='0'),
        sa.Column('offers_count', sa.Integer, server_default='0'),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
    )
    
    # Offers table
    op.create_table(
        'offers',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('orders.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('contractor_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('message', sa.Text, nullable=False),
        sa.Column('proposed_price', sa.Numeric(12, 2), nullable=False),
        sa.Column('price_type', sa.String(20), server_default="'fixed'"),
        sa.Column('currency', sa.String(3), server_default="'PLN'"),
        sa.Column('proposed_start_date', sa.Date),
        sa.Column('proposed_duration', sa.String(100)),
        sa.Column('proposed_deadline', sa.Date),
        sa.Column('status', postgresql.ENUM('pending', 'accepted', 'rejected', 'withdrawn', 'expired', name='offer_status', create_type=False), nullable=False, server_default='pending', index=True),
        sa.Column('client_response', sa.Text),
        sa.Column('responded_at', sa.DateTime),
        sa.Column('expires_at', sa.DateTime),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
    )
    
    # Contracts table
    op.create_table(
        'contracts',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('orders.id'), nullable=False, unique=True),
        sa.Column('offer_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('offers.id'), nullable=False),
        sa.Column('client_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('contractor_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('agreed_price', sa.Numeric(12, 2), nullable=False),
        sa.Column('platform_fee_rate', sa.Numeric(5, 4), nullable=False),
        sa.Column('terms', sa.Text),
        sa.Column('start_date', sa.Date),
        sa.Column('end_date', sa.Date),
        sa.Column('client_signed_at', sa.DateTime),
        sa.Column('contractor_signed_at', sa.DateTime),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
    )
    
    # Milestones table
    op.create_table(
        'milestones',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('orders.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('contract_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('contracts.id')),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('sort_order', sa.Integer, server_default='0'),
        sa.Column('status', postgresql.ENUM('pending', 'in_progress', 'submitted', 'approved', 'revision_requested', 'disputed', name='milestone_status', create_type=False), nullable=False, server_default='pending'),
        sa.Column('escrow_funded', sa.Boolean, server_default='false'),
        sa.Column('escrow_released', sa.Boolean, server_default='false'),
        sa.Column('estimated_days', sa.Integer),
        sa.Column('started_at', sa.DateTime),
        sa.Column('submitted_at', sa.DateTime),
        sa.Column('approved_at', sa.DateTime),
        sa.Column('released_at', sa.DateTime),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
    )
    
    # Reviews table
    op.create_table(
        'reviews',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('orders.id'), nullable=False),
        sa.Column('reviewer_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('reviewee_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('rating', sa.Integer, nullable=False),
        sa.Column('communication_rating', sa.Integer),
        sa.Column('quality_rating', sa.Integer),
        sa.Column('timeliness_rating', sa.Integer),
        sa.Column('comment', sa.Text),
        sa.Column('is_public', sa.Boolean, server_default='true'),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.UniqueConstraint('order_id', 'reviewer_id', name='uq_review_order_reviewer'),
    )
    
    # Disputes table
    op.create_table(
        'disputes',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('orders.id'), nullable=False),
        sa.Column('opened_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('reason', sa.Text, nullable=False),
        sa.Column('status', postgresql.ENUM('open', 'mediation', 'arbitration', 'resolved', 'closed', name='dispute_status', create_type=False), nullable=False, server_default='open'),
        sa.Column('resolution', sa.Text),
        sa.Column('resolved_at', sa.DateTime),
        sa.Column('resolved_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id')),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
    )
    
    # Messages table
    op.create_table(
        'messages',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('orders.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('sender_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('is_system', sa.Boolean, server_default='false'),
        sa.Column('read_at', sa.DateTime),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
    )
    
    # Payments table
    op.create_table(
        'payments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('orders.id')),
        sa.Column('milestone_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('milestones.id')),
        sa.Column('payer_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('payee_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id')),
        sa.Column('amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('currency', sa.String(3), server_default="'PLN'"),
        sa.Column('payment_method', sa.String(50)),
        sa.Column('stripe_payment_intent_id', sa.String(100)),
        sa.Column('stripe_transfer_id', sa.String(100)),
        sa.Column('status', postgresql.ENUM('pending', 'processing', 'completed', 'failed', 'refunded', name='payment_status', create_type=False), nullable=False, server_default='pending'),
        sa.Column('description', sa.String(500)),
        sa.Column('metadata', postgresql.JSONB),
        sa.Column('processed_at', sa.DateTime),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
    )
    
    # Notifications table
    op.create_table(
        'notifications',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('type', postgresql.ENUM('email', 'push', 'sms', 'in_app', name='notification_type', create_type=False), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('link', sa.String(500)),
        sa.Column('read_at', sa.DateTime),
        sa.Column('sent_at', sa.DateTime),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
    )
    
    # Attachments table
    op.create_table(
        'attachments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('orders.id', ondelete='CASCADE')),
        sa.Column('message_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('messages.id', ondelete='CASCADE')),
        sa.Column('uploaded_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('filename', sa.String(255), nullable=False),
        sa.Column('original_filename', sa.String(255), nullable=False),
        sa.Column('file_size', sa.Integer, nullable=False),
        sa.Column('mime_type', sa.String(100), nullable=False),
        sa.Column('storage_path', sa.String(500), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
    )
    
    # Create indexes
    op.create_index('idx_orders_status_created', 'orders', ['status', 'created_at'])
    op.create_index('idx_orders_category_status', 'orders', ['category_id', 'status'])
    op.create_index('idx_offers_order_status', 'offers', ['order_id', 'status'])
    op.create_index('idx_messages_order_created', 'messages', ['order_id', 'created_at'])
    op.create_index('idx_notifications_user_read', 'notifications', ['user_id', 'read_at'])


def downgrade() -> None:
    """Drop all tables and types."""
    
    # Drop tables in reverse order (respecting foreign keys)
    op.drop_table('attachments')
    op.drop_table('notifications')
    op.drop_table('payments')
    op.drop_table('messages')
    op.drop_table('disputes')
    op.drop_table('reviews')
    op.drop_table('milestones')
    op.drop_table('contracts')
    op.drop_table('offers')
    op.drop_table('orders')
    op.drop_table('categories')
    op.drop_table('users')
    
    # Drop ENUM types
    op.execute("DROP TYPE IF EXISTS notification_type")
    op.execute("DROP TYPE IF EXISTS payment_status")
    op.execute("DROP TYPE IF EXISTS dispute_status")
    op.execute("DROP TYPE IF EXISTS milestone_status")
    op.execute("DROP TYPE IF EXISTS offer_status")
    op.execute("DROP TYPE IF EXISTS escrow_status")
    op.execute("DROP TYPE IF EXISTS order_status")
    op.execute("DROP TYPE IF EXISTS verification_status")
    op.execute("DROP TYPE IF EXISTS user_status")
    op.execute("DROP TYPE IF EXISTS user_type")
