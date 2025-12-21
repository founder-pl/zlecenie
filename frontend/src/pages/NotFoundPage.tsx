/**
 * Zlecenie.net - 404 Not Found Page
 */
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { HomeIcon, MagnifyingGlassIcon } from '@heroicons/react/24/outline'

export function NotFoundPage() {
  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center px-4">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-center"
      >
        <div className="text-9xl font-bold bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent mb-4">
          404
        </div>
        <h1 className="text-3xl font-bold mb-4">Strona nie znaleziona</h1>
        <p className="text-slate-400 mb-8 max-w-md mx-auto">
          Ups! Strona, której szukasz, nie istnieje lub została przeniesiona.
        </p>
        <div className="flex flex-col sm:flex-row gap-4 justify-center">
          <Link
            to="/"
            className="inline-flex items-center justify-center gap-2 bg-emerald-500 hover:bg-emerald-600 text-white px-6 py-3 rounded-xl font-medium transition-colors"
          >
            <HomeIcon className="w-5 h-5" />
            Strona główna
          </Link>
          <Link
            to="/zlecenia"
            className="inline-flex items-center justify-center gap-2 bg-slate-800 hover:bg-slate-700 text-white px-6 py-3 rounded-xl font-medium transition-colors border border-slate-700"
          >
            <MagnifyingGlassIcon className="w-5 h-5" />
            Przeglądaj zlecenia
          </Link>
        </div>
      </motion.div>
    </div>
  )
}
