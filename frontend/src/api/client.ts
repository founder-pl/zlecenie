/**
 * Zlecenie.net - API Client
 */
import axios, { AxiosInstance, AxiosError } from 'axios'
import toast from 'react-hot-toast'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// Create axios instance
export const api: AxiosInstance = axios.create({
  baseURL: `${API_URL}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor - add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response interceptor - handle errors
api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as any

    // Handle 401 - try to refresh token
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true

      const refreshToken = localStorage.getItem('refresh_token')
      if (refreshToken) {
        try {
          const response = await axios.post(`${API_URL}/api/v1/auth/refresh`, {
            refresh_token: refreshToken,
          })

          const { access_token, refresh_token } = response.data
          localStorage.setItem('access_token', access_token)
          localStorage.setItem('refresh_token', refresh_token)

          originalRequest.headers.Authorization = `Bearer ${access_token}`
          return api(originalRequest)
        } catch (refreshError) {
          // Refresh failed - logout
          localStorage.removeItem('access_token')
          localStorage.removeItem('refresh_token')
          window.location.href = '/logowanie'
        }
      }
    }

    // Handle other errors
    const message = (error.response?.data as any)?.detail || 'Wystąpił błąd'
    
    if (error.response?.status !== 401) {
      toast.error(message)
    }

    return Promise.reject(error)
  }
)

// Auth API
export const authApi = {
  login: (email: string, password: string) =>
    api.post('/auth/login', { email, password }),

  register: (data: RegisterData) =>
    api.post('/auth/register', data),

  refresh: (refreshToken: string) =>
    api.post('/auth/refresh', { refresh_token: refreshToken }),

  me: () => api.get('/auth/me'),

  logout: () => api.post('/auth/logout'),
}

// Orders API
export const ordersApi = {
  list: (params?: OrderFilters) =>
    api.get('/orders', { params }),

  get: (id: string) =>
    api.get(`/orders/${id}`),

  create: (data: CreateOrderData) =>
    api.post('/orders', data),

  update: (id: string, data: Partial<CreateOrderData>) =>
    api.patch(`/orders/${id}`, data),

  publish: (id: string) =>
    api.post(`/orders/${id}/publish`),

  cancel: (id: string, reason?: string) =>
    api.post(`/orders/${id}/cancel`, null, { params: { reason } }),

  analyze: (id: string) =>
    api.get(`/orders/${id}/analyze`),
}

// Offers API
export const offersApi = {
  listForOrder: (orderId: string) =>
    api.get(`/offers/${orderId}`),

  listMy: () =>
    api.get('/offers/my'),

  create: (orderId: string, data: CreateOfferData) =>
    api.post(`/offers/${orderId}`, data),

  accept: (offerId: string) =>
    api.post(`/offers/${offerId}/accept`),

  reject: (offerId: string, reason?: string) =>
    api.post(`/offers/${offerId}/reject`, { reason }),

  withdraw: (offerId: string) =>
    api.post(`/offers/${offerId}/withdraw`),
}

// Categories API
export const categoriesApi = {
  list: () => api.get('/categories'),
  get: (slug: string) => api.get(`/categories/${slug}`),
}

// Users API
export const usersApi = {
  getProfile: (id: string) =>
    api.get(`/users/${id}`),

  updateProfile: (data: UpdateProfileData) =>
    api.patch('/users/me', data),

  changePassword: (currentPassword: string, newPassword: string) =>
    api.post('/users/me/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    }),

  verifyBusiness: (nip: string) =>
    api.post('/users/me/verify-business', null, { params: { nip } }),
}

// Escrow API
export const escrowApi = {
  fund: (orderId: string, amount: number, paymentMethod: string) =>
    api.post('/escrow/fund', {
      order_id: orderId,
      amount,
      payment_method: paymentMethod,
    }),

  getStatus: (orderId: string) =>
    api.get(`/escrow/${orderId}/status`),

  releaseMilestone: (milestoneId: string) =>
    api.post('/escrow/release', { milestone_id: milestoneId }),
}

// Types
export interface RegisterData {
  email: string
  password: string
  first_name: string
  last_name: string
  phone?: string
  user_type: 'private' | 'business'
  company_name?: string
  nip?: string
}

export interface CreateOrderData {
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
  requires_business?: boolean
  requires_verified?: boolean
}

export interface OrderFilters {
  page?: number
  per_page?: number
  category_slug?: string
  city?: string
  location_type?: string
  budget_min?: number
  budget_max?: number
  urgency?: string
  search?: string
  sort_by?: string
  sort_order?: 'asc' | 'desc'
}

export interface CreateOfferData {
  message: string
  proposed_price: number
  price_type: 'fixed' | 'hourly'
  proposed_duration?: string
  proposed_deadline?: string
}

export interface UpdateProfileData {
  first_name?: string
  last_name?: string
  display_name?: string
  bio?: string
  phone?: string
  company_name?: string
  company_address?: string
  company_city?: string
}
