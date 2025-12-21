/**
 * Zlecenie.net - Orders Page
 */
import { useState, useEffect } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { motion } from 'framer-motion'
import { useQuery } from '@tanstack/react-query'
import { 
  MagnifyingGlassIcon,
  FunnelIcon,
  MapPinIcon,
  ClockIcon,
  CurrencyDollarIcon,
  BuildingOfficeIcon,
  CheckBadgeIcon,
  EyeIcon,
  ChatBubbleLeftRightIcon,
  XMarkIcon
} from '@heroicons/react/24/outline'
import { ordersApi, categoriesApi } from '../api/client'
import type { Order, Category } from '../types'
import clsx from 'clsx'

const urgencyLabels: Record<string, { label: string; color: string }> = {
  low: { label: 'Niski priorytet', color: 'bg-slate-500' },
  normal: { label: 'Normalny', color: 'bg-blue-500' },
  high: { label: 'Pilne', color: 'bg-amber-500' },
  urgent: { label: 'Bardzo pilne', color: 'bg-red-500' }
}

const locationLabels: Record<string, string> = {
  remote: 'Zdalnie',
  onsite: 'Na miejscu',
  hybrid: 'Hybrydowo'
}

export function OrdersPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [showFilters, setShowFilters] = useState(false)
  
  // Filters state
  const [search, setSearch] = useState(searchParams.get('search') || '')
  const [categorySlug, setCategorySlug] = useState(searchParams.get('category') || '')
  const [city, setCity] = useState(searchParams.get('city') || '')
  const [locationType, setLocationType] = useState(searchParams.get('location') || '')
  const [urgency, setUrgency] = useState(searchParams.get('urgency') || '')
  const [budgetMin, setBudgetMin] = useState(searchParams.get('budget_min') || '')
  const [budgetMax, setBudgetMax] = useState(searchParams.get('budget_max') || '')
  
  const page = parseInt(searchParams.get('page') || '1')

  // Fetch categories
  const { data: categoriesData } = useQuery({
    queryKey: ['categories'],
    queryFn: () => categoriesApi.list()
  })
  const categories: Category[] = categoriesData?.data?.categories || []

  // Fetch orders
  const { data: ordersData, isLoading } = useQuery({
    queryKey: ['orders', { page, search, categorySlug, city, locationType, urgency, budgetMin, budgetMax }],
    queryFn: () => ordersApi.list({
      page,
      per_page: 12,
      search: search || undefined,
      category_slug: categorySlug || undefined,
      city: city || undefined,
      location_type: locationType || undefined,
      urgency: urgency || undefined,
      budget_min: budgetMin ? parseFloat(budgetMin) : undefined,
      budget_max: budgetMax ? parseFloat(budgetMax) : undefined,
      sort_by: 'created_at',
      sort_order: 'desc'
    })
  })

  const orders: Order[] = ordersData?.data?.orders || []
  const totalPages = ordersData?.data?.pages || 1

  // Update URL when filters change
  const applyFilters = () => {
    const params = new URLSearchParams()
    if (search) params.set('search', search)
    if (categorySlug) params.set('category', categorySlug)
    if (city) params.set('city', city)
    if (locationType) params.set('location', locationType)
    if (urgency) params.set('urgency', urgency)
    if (budgetMin) params.set('budget_min', budgetMin)
    if (budgetMax) params.set('budget_max', budgetMax)
    params.set('page', '1')
    setSearchParams(params)
    setShowFilters(false)
  }

  const clearFilters = () => {
    setSearch('')
    setCategorySlug('')
    setCity('')
    setLocationType('')
    setUrgency('')
    setBudgetMin('')
    setBudgetMax('')
    setSearchParams({})
  }

  const formatBudget = (order: Order) => {
    if (order.budget_min && order.budget_max) {
      if (order.budget_min === order.budget_max) {
        return `${order.budget_min.toLocaleString()} PLN`
      }
      return `${order.budget_min.toLocaleString()} - ${order.budget_max.toLocaleString()} PLN`
    }
    if (order.budget_max) return `do ${order.budget_max.toLocaleString()} PLN`
    if (order.budget_min) return `od ${order.budget_min.toLocaleString()} PLN`
    return 'Do uzgodnienia'
  }

  return (
    <div className="min-h-screen bg-slate-950 py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold mb-2">Przeglądaj zlecenia</h1>
          <p className="text-slate-400">
            Znajdź zlecenie dopasowane do Twoich umiejętności
          </p>
        </div>

        {/* Search & Filters Bar */}
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-4 mb-6">
          <div className="flex flex-col md:flex-row gap-4">
            {/* Search Input */}
            <div className="flex-1 relative">
              <MagnifyingGlassIcon className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
              <input
                type="text"
                placeholder="Szukaj zleceń..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && applyFilters()}
                className="w-full pl-10 pr-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-transparent outline-none text-white placeholder-slate-400"
              />
            </div>

            {/* Category Select */}
            <select
              value={categorySlug}
              onChange={(e) => setCategorySlug(e.target.value)}
              className="px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white appearance-none cursor-pointer"
            >
              <option value="">Wszystkie kategorie</option>
              {categories.map((cat) => (
                <option key={cat.id} value={cat.slug}>{cat.name}</option>
              ))}
            </select>

            {/* Filter Button */}
            <button
              onClick={() => setShowFilters(!showFilters)}
              className={clsx(
                "flex items-center gap-2 px-4 py-3 rounded-lg font-medium transition-colors",
                showFilters 
                  ? "bg-emerald-500 text-white" 
                  : "bg-slate-800 text-slate-300 hover:bg-slate-700"
              )}
            >
              <FunnelIcon className="w-5 h-5" />
              Filtry
            </button>

            {/* Search Button */}
            <button
              onClick={applyFilters}
              className="bg-emerald-500 hover:bg-emerald-600 text-white px-6 py-3 rounded-lg font-medium transition-colors"
            >
              Szukaj
            </button>
          </div>

          {/* Expanded Filters */}
          {showFilters && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="mt-4 pt-4 border-t border-slate-800 grid grid-cols-1 md:grid-cols-4 gap-4"
            >
              <div>
                <label className="block text-sm text-slate-400 mb-2">Miasto</label>
                <input
                  type="text"
                  placeholder="np. Warszawa"
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="w-full px-4 py-2 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                />
              </div>

              <div>
                <label className="block text-sm text-slate-400 mb-2">Lokalizacja</label>
                <select
                  value={locationType}
                  onChange={(e) => setLocationType(e.target.value)}
                  className="w-full px-4 py-2 bg-slate-800 border border-slate-700 rounded-lg outline-none text-white"
                >
                  <option value="">Wszystkie</option>
                  <option value="remote">Zdalnie</option>
                  <option value="onsite">Na miejscu</option>
                  <option value="hybrid">Hybrydowo</option>
                </select>
              </div>

              <div>
                <label className="block text-sm text-slate-400 mb-2">Pilność</label>
                <select
                  value={urgency}
                  onChange={(e) => setUrgency(e.target.value)}
                  className="w-full px-4 py-2 bg-slate-800 border border-slate-700 rounded-lg outline-none text-white"
                >
                  <option value="">Wszystkie</option>
                  <option value="low">Niski priorytet</option>
                  <option value="normal">Normalny</option>
                  <option value="high">Pilne</option>
                  <option value="urgent">Bardzo pilne</option>
                </select>
              </div>

              <div>
                <label className="block text-sm text-slate-400 mb-2">Budżet (PLN)</label>
                <div className="flex gap-2">
                  <input
                    type="number"
                    placeholder="Od"
                    value={budgetMin}
                    onChange={(e) => setBudgetMin(e.target.value)}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg outline-none text-white"
                  />
                  <input
                    type="number"
                    placeholder="Do"
                    value={budgetMax}
                    onChange={(e) => setBudgetMax(e.target.value)}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg outline-none text-white"
                  />
                </div>
              </div>

              <div className="md:col-span-4 flex justify-end">
                <button
                  onClick={clearFilters}
                  className="text-slate-400 hover:text-white transition-colors flex items-center gap-1"
                >
                  <XMarkIcon className="w-4 h-4" />
                  Wyczyść filtry
                </button>
              </div>
            </motion.div>
          )}
        </div>

        {/* Results */}
        {isLoading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="bg-slate-900 rounded-xl border border-slate-800 p-6 animate-pulse">
                <div className="h-4 bg-slate-800 rounded w-3/4 mb-4" />
                <div className="h-3 bg-slate-800 rounded w-full mb-2" />
                <div className="h-3 bg-slate-800 rounded w-5/6 mb-4" />
                <div className="h-8 bg-slate-800 rounded w-1/3" />
              </div>
            ))}
          </div>
        ) : orders.length === 0 ? (
          <div className="text-center py-20">
            <MagnifyingGlassIcon className="w-16 h-16 text-slate-600 mx-auto mb-4" />
            <h3 className="text-xl font-semibold mb-2">Nie znaleziono zleceń</h3>
            <p className="text-slate-400 mb-6">Spróbuj zmienić kryteria wyszukiwania</p>
            <button
              onClick={clearFilters}
              className="text-emerald-400 hover:text-emerald-300 font-medium"
            >
              Wyczyść filtry
            </button>
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {orders.map((order, index) => (
                <motion.div
                  key={order.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                >
                  <Link
                    to={`/zlecenia/${order.id}`}
                    className="block bg-slate-900 rounded-xl border border-slate-800 hover:border-emerald-500/50 transition-colors overflow-hidden group"
                  >
                    {/* Header */}
                    <div className="p-6 pb-4">
                      <div className="flex items-start justify-between gap-4 mb-3">
                        <div className="flex-1">
                          {order.category && (
                            <span 
                              className="inline-block text-xs font-medium px-2 py-1 rounded mb-2"
                              style={{ 
                                backgroundColor: `${order.category.color}20`,
                                color: order.category.color 
                              }}
                            >
                              {order.category.name}
                            </span>
                          )}
                          <h3 className="font-semibold text-lg group-hover:text-emerald-400 transition-colors line-clamp-2">
                            {order.title}
                          </h3>
                        </div>
                        <span className={clsx(
                          "flex-shrink-0 text-xs font-medium px-2 py-1 rounded",
                          urgencyLabels[order.urgency]?.color
                        )}>
                          {urgencyLabels[order.urgency]?.label}
                        </span>
                      </div>

                      <p className="text-slate-400 text-sm line-clamp-2 mb-4">
                        {order.ai_summary || order.description}
                      </p>

                      {/* Budget */}
                      <div className="flex items-center gap-2 text-emerald-400 font-semibold">
                        <CurrencyDollarIcon className="w-5 h-5" />
                        {formatBudget(order)}
                      </div>
                    </div>

                    {/* Footer */}
                    <div className="px-6 py-4 bg-slate-800/50 border-t border-slate-800">
                      <div className="flex items-center justify-between text-sm text-slate-400">
                        <div className="flex items-center gap-4">
                          <span className="flex items-center gap-1">
                            <MapPinIcon className="w-4 h-4" />
                            {order.city || locationLabels[order.location_type]}
                          </span>
                          <span className="flex items-center gap-1">
                            <ClockIcon className="w-4 h-4" />
                            {new Date(order.created_at).toLocaleDateString('pl')}
                          </span>
                        </div>
                        <div className="flex items-center gap-3">
                          <span className="flex items-center gap-1">
                            <EyeIcon className="w-4 h-4" />
                            {order.views_count}
                          </span>
                          <span className="flex items-center gap-1">
                            <ChatBubbleLeftRightIcon className="w-4 h-4" />
                            {order.offers_count}
                          </span>
                        </div>
                      </div>

                      {/* Client info */}
                      <div className="mt-3 pt-3 border-t border-slate-700 flex items-center gap-2">
                        {order.client.avatar_url ? (
                          <img 
                            src={order.client.avatar_url} 
                            alt="" 
                            className="w-6 h-6 rounded-full"
                          />
                        ) : (
                          <div className="w-6 h-6 rounded-full bg-slate-700" />
                        )}
                        <span className="text-sm truncate">{order.client.display_name}</span>
                        {order.client.verification_status === 'verified' && (
                          <CheckBadgeIcon className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                        )}
                        {order.client.user_type === 'business' && (
                          <BuildingOfficeIcon className="w-4 h-4 text-cyan-400 flex-shrink-0" />
                        )}
                      </div>
                    </div>
                  </Link>
                </motion.div>
              ))}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="mt-8 flex justify-center gap-2">
                {[...Array(totalPages)].map((_, i) => (
                  <button
                    key={i}
                    onClick={() => {
                      const params = new URLSearchParams(searchParams)
                      params.set('page', String(i + 1))
                      setSearchParams(params)
                    }}
                    className={clsx(
                      "px-4 py-2 rounded-lg font-medium transition-colors",
                      page === i + 1
                        ? "bg-emerald-500 text-white"
                        : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                    )}
                  >
                    {i + 1}
                  </button>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
