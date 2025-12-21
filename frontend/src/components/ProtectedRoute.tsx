/**
 * Zlecenie.net - Protected Route Component
 */
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'

export function ProtectedRoute() {
  const { isAuthenticated } = useAuthStore()
  const location = useLocation()

  if (!isAuthenticated) {
    // Redirect to login with return URL
    return <Navigate to="/logowanie" state={{ from: location }} replace />
  }

  return <Outlet />
}
