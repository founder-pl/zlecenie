/**
 * Zlecenie.net - Auth Hook
 * Wrapper around auth store with additional utilities
 */
import { useEffect, useCallback } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'

export function useAuth() {
  const store = useAuthStore()
  const navigate = useNavigate()
  const location = useLocation()

  // Initialize - fetch user on mount if we have a token
  useEffect(() => {
    const token = localStorage.getItem('access_token')
    if (token && !store.user) {
      store.fetchUser()
    }
  }, [])

  // Login with redirect
  const loginWithRedirect = useCallback(async (email: string, password: string) => {
    const success = await store.login(email, password)
    if (success) {
      const from = (location.state as any)?.from?.pathname || '/panel'
      navigate(from, { replace: true })
    }
    return success
  }, [store.login, navigate, location])

  // Logout with redirect
  const logoutWithRedirect = useCallback(() => {
    store.logout()
    navigate('/', { replace: true })
  }, [store.logout, navigate])

  // Check if user has specific type
  const hasUserType = useCallback((type: 'private' | 'business' | 'premium') => {
    return store.user?.user_type === type
  }, [store.user])

  // Check if user is verified
  const isVerified = useCallback(() => {
    return store.user?.verification_status === 'verified'
  }, [store.user])

  // Check if user can perform business actions
  const canDoBusinessActions = useCallback(() => {
    return store.user?.user_type === 'business' && store.user?.verification_status === 'verified'
  }, [store.user])

  return {
    // State
    user: store.user,
    isAuthenticated: store.isAuthenticated,
    isLoading: store.isLoading,
    error: store.error,

    // Actions
    login: store.login,
    loginWithRedirect,
    logout: store.logout,
    logoutWithRedirect,
    register: store.register,
    fetchUser: store.fetchUser,
    clearError: store.clearError,

    // Utilities
    hasUserType,
    isVerified,
    canDoBusinessActions,
    isBusiness: store.user?.user_type === 'business',
    isPremium: store.user?.user_type === 'premium',
  }
}

/**
 * Hook to require authentication
 * Redirects to login if not authenticated
 */
export function useRequireAuth() {
  const { isAuthenticated, isLoading } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      navigate('/logowanie', { state: { from: location }, replace: true })
    }
  }, [isAuthenticated, isLoading, navigate, location])

  return { isAuthenticated, isLoading }
}

/**
 * Hook to require specific user type
 */
export function useRequireUserType(requiredType: 'business' | 'premium') {
  const { user, isAuthenticated, isLoading } = useAuth()
  const navigate = useNavigate()

  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      if (user?.user_type !== requiredType) {
        navigate('/panel', { replace: true })
      }
    }
  }, [user, isAuthenticated, isLoading, requiredType, navigate])

  return { user, isLoading }
}
