/**
 * Zlecenie.net - TypeScript Types
 */

export interface User {
  id: string
  email: string
  first_name: string
  last_name: string
  display_name: string
  avatar_url?: string
  bio?: string
  user_type: 'private' | 'business' | 'premium'
  status: 'pending' | 'active' | 'suspended' | 'banned'
  verification_status: 'none' | 'pending' | 'verified' | 'rejected'
  company_name?: string
  nip?: string
  company_city?: string
  rating_as_client: number
  rating_as_contractor: number
  reviews_count: number
  orders_completed: number
  created_at: string
}

export interface Category {
  id: string
  name: string
  slug: string
  description?: string
  icon?: string
  color?: string
  orders_count: number
  active_orders: number
  parent_id?: string
}

export interface Order {
  id: string
  reference_number: string
  title: string
  description: string
  requirements?: string
  ai_summary?: string
  quality_score: number
  category?: Category
  budget_min?: number
  budget_max?: number
  budget_type: 'fixed' | 'hourly' | 'negotiable'
  currency: string
  location_type: 'remote' | 'onsite' | 'hybrid'
  city?: string
  deadline?: string
  start_date?: string
  estimated_duration?: string
  urgency: 'low' | 'normal' | 'high' | 'urgent'
  status: OrderStatus
  published_at?: string
  expires_at?: string
  requires_business: boolean
  requires_verified: boolean
  views_count: number
  offers_count: number
  client: UserPublic
  created_at: string
  updated_at: string
}

export type OrderStatus = 
  | 'draft'
  | 'published'
  | 'accepting_offers'
  | 'in_progress'
  | 'pending_approval'
  | 'completed'
  | 'disputed'
  | 'cancelled'
  | 'expired'

export interface UserPublic {
  id: string
  display_name: string
  avatar_url?: string
  bio?: string
  user_type: string
  verification_status: string
  company_name?: string
  company_city?: string
  rating_as_contractor: number
  reviews_count: number
  orders_completed: number
  created_at: string
}

export interface Offer {
  id: string
  order_id: string
  message: string
  proposed_price: number
  price_type: 'fixed' | 'hourly'
  currency: string
  proposed_start_date?: string
  proposed_duration?: string
  proposed_deadline?: string
  status: 'pending' | 'accepted' | 'rejected' | 'withdrawn' | 'expired'
  milestones?: Milestone[]
  contractor: UserPublic
  client_response?: string
  responded_at?: string
  created_at: string
  expires_at?: string
}

export interface Milestone {
  id: string
  title: string
  description?: string
  amount: number
  status: 'pending' | 'in_progress' | 'submitted' | 'approved' | 'revision_requested' | 'disputed'
  escrow_funded: boolean
  escrow_released: boolean
  estimated_days?: number
}

export interface OrdersResponse {
  orders: Order[]
  total: number
  page: number
  per_page: number
  pages: number
}

export interface OffersResponse {
  offers: Offer[]
  total: number
}

export interface AIAnalysis {
  suggested_category_id?: string
  suggested_category_name?: string
  quality_score: number
  quality_issues: string[]
  suggested_improvements: string[]
  price_estimate_min?: number
  price_estimate_max?: number
  summary: string
}

export interface EscrowStatus {
  order_id: string
  escrow_status: string
  escrow_amount: number
  total_funded: number
  total_released: number
  total_pending: number
  milestones: MilestoneEscrow[]
}

export interface MilestoneEscrow {
  id: string
  title: string
  amount: number
  status: string
  escrow_funded: boolean
  escrow_released: boolean
  released_at?: string
}

// Form types
export interface LoginFormData {
  email: string
  password: string
}

export interface RegisterFormData {
  email: string
  password: string
  confirmPassword: string
  first_name: string
  last_name: string
  phone?: string
  user_type: 'private' | 'business'
  company_name?: string
  nip?: string
  acceptTerms: boolean
}

export interface OrderFormData {
  title: string
  description: string
  requirements?: string
  category_id?: string
  budget_min?: number
  budget_max?: number
  budget_type: 'fixed' | 'hourly' | 'negotiable'
  location_type: 'remote' | 'onsite' | 'hybrid'
  city?: string
  deadline?: string
  urgency: 'low' | 'normal' | 'high' | 'urgent'
  requires_business: boolean
  requires_verified: boolean
}

export interface OfferFormData {
  message: string
  proposed_price: number
  price_type: 'fixed' | 'hourly'
  proposed_duration?: string
  proposed_deadline?: string
}
