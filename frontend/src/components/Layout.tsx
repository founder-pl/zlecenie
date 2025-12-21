/**
 * Zlecenie.net - Layout Component
 */
import { useState } from 'react'
import { Outlet, Link, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { 
  Bars3Icon, 
  XMarkIcon,
  UserCircleIcon,
  PlusCircleIcon,
  MagnifyingGlassIcon,
  ArrowRightOnRectangleIcon,
  Cog6ToothIcon,
  BuildingOfficeIcon,
  CheckBadgeIcon
} from '@heroicons/react/24/outline'
import { useAuthStore } from '../stores/authStore'
import clsx from 'clsx'

export function Layout() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [userMenuOpen, setUserMenuOpen] = useState(false)
  const { user, isAuthenticated, logout } = useAuthStore()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  return (
    <div className="min-h-screen bg-slate-950 text-white">
      {/* Header */}
      <header className="fixed top-0 left-0 right-0 z-50 bg-slate-900/80 backdrop-blur-xl border-b border-slate-800">
        <nav className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo */}
            <Link to="/" className="flex items-center gap-2">
              <div className="w-10 h-10 bg-gradient-to-br from-emerald-400 to-emerald-600 rounded-xl flex items-center justify-center">
                <span className="text-xl font-bold">Z</span>
              </div>
              <span className="text-xl font-bold bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent">
                zlecenie.net
              </span>
            </Link>

            {/* Desktop Navigation */}
            <div className="hidden md:flex items-center gap-6">
              <Link 
                to="/zlecenia" 
                className="text-slate-300 hover:text-white transition-colors flex items-center gap-2"
              >
                <MagnifyingGlassIcon className="w-5 h-5" />
                Przeglądaj zlecenia
              </Link>
              
              {isAuthenticated ? (
                <>
                  <Link 
                    to="/dodaj-zlecenie"
                    className="bg-emerald-500 hover:bg-emerald-600 text-white px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2"
                  >
                    <PlusCircleIcon className="w-5 h-5" />
                    Dodaj zlecenie
                  </Link>
                  
                  {/* User Menu */}
                  <div className="relative">
                    <button
                      onClick={() => setUserMenuOpen(!userMenuOpen)}
                      className="flex items-center gap-2 text-slate-300 hover:text-white transition-colors"
                    >
                      {user?.avatar_url ? (
                        <img 
                          src={user.avatar_url} 
                          alt="" 
                          className="w-8 h-8 rounded-full object-cover"
                        />
                      ) : (
                        <UserCircleIcon className="w-8 h-8" />
                      )}
                      <span className="max-w-[150px] truncate">{user?.display_name}</span>
                      {user?.verification_status === 'verified' && (
                        <CheckBadgeIcon className="w-5 h-5 text-emerald-400" />
                      )}
                    </button>

                    <AnimatePresence>
                      {userMenuOpen && (
                        <motion.div
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                          exit={{ opacity: 0, y: 10 }}
                          className="absolute right-0 mt-2 w-56 bg-slate-800 rounded-xl shadow-xl border border-slate-700 py-2"
                        >
                          <div className="px-4 py-2 border-b border-slate-700">
                            <p className="text-sm text-slate-400">Zalogowany jako</p>
                            <p className="font-medium truncate">{user?.email}</p>
                            {user?.user_type === 'business' && (
                              <span className="inline-flex items-center gap-1 mt-1 text-xs text-emerald-400">
                                <BuildingOfficeIcon className="w-3 h-3" />
                                Konto firmowe
                              </span>
                            )}
                          </div>
                          
                          <Link
                            to="/panel"
                            onClick={() => setUserMenuOpen(false)}
                            className="flex items-center gap-2 px-4 py-2 text-slate-300 hover:bg-slate-700 hover:text-white transition-colors"
                          >
                            <Cog6ToothIcon className="w-5 h-5" />
                            Panel użytkownika
                          </Link>
                          
                          <Link
                            to="/profil"
                            onClick={() => setUserMenuOpen(false)}
                            className="flex items-center gap-2 px-4 py-2 text-slate-300 hover:bg-slate-700 hover:text-white transition-colors"
                          >
                            <UserCircleIcon className="w-5 h-5" />
                            Mój profil
                          </Link>
                          
                          <button
                            onClick={handleLogout}
                            className="w-full flex items-center gap-2 px-4 py-2 text-red-400 hover:bg-slate-700 transition-colors"
                          >
                            <ArrowRightOnRectangleIcon className="w-5 h-5" />
                            Wyloguj się
                          </button>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                </>
              ) : (
                <>
                  <Link 
                    to="/logowanie"
                    className="text-slate-300 hover:text-white transition-colors"
                  >
                    Zaloguj się
                  </Link>
                  <Link 
                    to="/rejestracja"
                    className="bg-emerald-500 hover:bg-emerald-600 text-white px-4 py-2 rounded-lg font-medium transition-colors"
                  >
                    Zarejestruj się
                  </Link>
                </>
              )}
            </div>

            {/* Mobile menu button */}
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="md:hidden text-slate-300 hover:text-white"
            >
              {mobileMenuOpen ? (
                <XMarkIcon className="w-6 h-6" />
              ) : (
                <Bars3Icon className="w-6 h-6" />
              )}
            </button>
          </div>
        </nav>

        {/* Mobile Menu */}
        <AnimatePresence>
          {mobileMenuOpen && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="md:hidden bg-slate-900 border-t border-slate-800"
            >
              <div className="px-4 py-4 space-y-4">
                <Link 
                  to="/zlecenia"
                  onClick={() => setMobileMenuOpen(false)}
                  className="block text-slate-300 hover:text-white"
                >
                  Przeglądaj zlecenia
                </Link>
                
                {isAuthenticated ? (
                  <>
                    <Link 
                      to="/dodaj-zlecenie"
                      onClick={() => setMobileMenuOpen(false)}
                      className="block bg-emerald-500 text-white px-4 py-2 rounded-lg text-center"
                    >
                      Dodaj zlecenie
                    </Link>
                    <Link 
                      to="/panel"
                      onClick={() => setMobileMenuOpen(false)}
                      className="block text-slate-300 hover:text-white"
                    >
                      Panel użytkownika
                    </Link>
                    <button
                      onClick={() => {
                        handleLogout()
                        setMobileMenuOpen(false)
                      }}
                      className="block text-red-400"
                    >
                      Wyloguj się
                    </button>
                  </>
                ) : (
                  <>
                    <Link 
                      to="/logowanie"
                      onClick={() => setMobileMenuOpen(false)}
                      className="block text-slate-300 hover:text-white"
                    >
                      Zaloguj się
                    </Link>
                    <Link 
                      to="/rejestracja"
                      onClick={() => setMobileMenuOpen(false)}
                      className="block bg-emerald-500 text-white px-4 py-2 rounded-lg text-center"
                    >
                      Zarejestruj się
                    </Link>
                  </>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </header>

      {/* Main Content */}
      <main className="pt-16">
        <Outlet />
      </main>

      {/* Footer */}
      <footer className="bg-slate-900 border-t border-slate-800 mt-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
            <div>
              <Link to="/" className="flex items-center gap-2 mb-4">
                <div className="w-8 h-8 bg-gradient-to-br from-emerald-400 to-emerald-600 rounded-lg flex items-center justify-center">
                  <span className="text-lg font-bold">Z</span>
                </div>
                <span className="text-lg font-bold">zlecenie.net</span>
              </Link>
              <p className="text-slate-400 text-sm">
                Gdzie zlecenie staje się umową. Bezpieczna platforma łącząca zleceniodawców z wykonawcami.
              </p>
            </div>

            <div>
              <h4 className="font-semibold mb-4">Dla zleceniodawców</h4>
              <ul className="space-y-2 text-sm text-slate-400">
                <li><Link to="/dodaj-zlecenie" className="hover:text-white transition-colors">Dodaj zlecenie</Link></li>
                <li><Link to="/jak-to-dziala" className="hover:text-white transition-colors">Jak to działa</Link></li>
                <li><Link to="/cennik" className="hover:text-white transition-colors">Cennik</Link></li>
              </ul>
            </div>

            <div>
              <h4 className="font-semibold mb-4">Dla wykonawców</h4>
              <ul className="space-y-2 text-sm text-slate-400">
                <li><Link to="/zlecenia" className="hover:text-white transition-colors">Przeglądaj zlecenia</Link></li>
                <li><Link to="/weryfikacja" className="hover:text-white transition-colors">Weryfikacja firmy</Link></li>
                <li><Link to="/plany" className="hover:text-white transition-colors">Plany subskrypcji</Link></li>
              </ul>
            </div>

            <div>
              <h4 className="font-semibold mb-4">Informacje</h4>
              <ul className="space-y-2 text-sm text-slate-400">
                <li><Link to="/regulamin" className="hover:text-white transition-colors">Regulamin</Link></li>
                <li><Link to="/polityka-prywatnosci" className="hover:text-white transition-colors">Polityka prywatności</Link></li>
                <li><Link to="/kontakt" className="hover:text-white transition-colors">Kontakt</Link></li>
              </ul>
            </div>
          </div>

          <div className="mt-8 pt-8 border-t border-slate-800 text-center text-sm text-slate-500">
            <p>© 2024 zlecenie.net. Wszystkie prawa zastrzeżone.</p>
          </div>
        </div>
      </footer>
    </div>
  )
}
