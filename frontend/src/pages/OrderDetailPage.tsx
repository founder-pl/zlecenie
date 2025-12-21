/**
 * Zlecenie.net - Order Detail Page
 */
import { useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import toast from 'react-hot-toast'
import { 
  MapPinIcon,
  ClockIcon,
  CurrencyDollarIcon,
  BuildingOfficeIcon,
  CheckBadgeIcon,
  EyeIcon,
  ChatBubbleLeftRightIcon,
  CalendarIcon,
  DocumentTextIcon,
  ShieldCheckIcon,
  StarIcon,
  PaperAirplaneIcon,
  ChevronLeftIcon
} from '@heroicons/react/24/outline'
import { ordersApi, offersApi } from '../api/client'
import { useAuthStore } from '../stores/authStore'
import type { Order, Offer } from '../types'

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

export function OrderDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { user, isAuthenticated } = useAuthStore()
  
  const [showOfferForm, setShowOfferForm] = useState(false)
  const [offerMessage, setOfferMessage] = useState('')
  const [offerPrice, setOfferPrice] = useState('')
  const [offerDuration, setOfferDuration] = useState('')

  // Fetch order
  const { data: orderData, isLoading } = useQuery({
    queryKey: ['order', id],
    queryFn: () => ordersApi.get(id!),
    enabled: !!id
  })
  const order: Order | undefined = orderData?.data

  // Fetch offers (if user is order owner)
  const { data: offersData } = useQuery({
    queryKey: ['offers', id],
    queryFn: () => offersApi.listForOrder(id!),
    enabled: !!id && !!user && order?.client?.id === user?.id
  })
  const offers: Offer[] = offersData?.data?.offers || []

  // Submit offer mutation
  const submitOfferMutation = useMutation({
    mutationFn: () => offersApi.create(id!, {
      message: offerMessage,
      proposed_price: parseFloat(offerPrice),
      price_type: 'fixed',
      proposed_duration: offerDuration
    }),
    onSuccess: () => {
      toast.success('Oferta została wysłana!')
      setShowOfferForm(false)
      setOfferMessage('')
      setOfferPrice('')
      setOfferDuration('')
      queryClient.invalidateQueries({ queryKey: ['order', id] })
    },
    onError: () => {
      toast.error('Nie udało się wysłać oferty')
    }
  })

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

  const isOwner = user && order?.client?.id === user.id
  const canSubmitOffer = isAuthenticated && !isOwner && order?.status === 'published'

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-950 py-8">
        <div className="max-w-4xl mx-auto px-4">
          <div className="animate-pulse">
            <div className="h-8 bg-slate-800 rounded w-3/4 mb-4" />
            <div className="h-4 bg-slate-800 rounded w-full mb-2" />
            <div className="h-4 bg-slate-800 rounded w-5/6 mb-8" />
            <div className="h-64 bg-slate-800 rounded" />
          </div>
        </div>
      </div>
    )
  }

  if (!order) {
    return (
      <div className="min-h-screen bg-slate-950 py-8">
        <div className="max-w-4xl mx-auto px-4 text-center">
          <h1 className="text-2xl font-bold mb-4">Zlecenie nie znalezione</h1>
          <Link to="/zlecenia" className="text-emerald-400 hover:text-emerald-300">
            Wróć do listy zleceń
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-950 py-8">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Back button */}
        <Link 
          to="/zlecenia"
          className="inline-flex items-center gap-1 text-slate-400 hover:text-white mb-6 transition-colors"
        >
          <ChevronLeftIcon className="w-5 h-5" />
          Wróć do listy
        </Link>

        {/* Main content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left column - Order details */}
          <div className="lg:col-span-2 space-y-6">
            {/* Header */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-slate-900 rounded-xl border border-slate-800 p-6"
            >
              <div className="flex items-start justify-between gap-4 mb-4">
                <div>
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
                  <h1 className="text-2xl font-bold">{order.title}</h1>
                  <p className="text-slate-400 text-sm mt-1">
                    #{order.reference_number}
                  </p>
                </div>
                <span className={`text-xs font-medium px-3 py-1 rounded ${urgencyLabels[order.urgency]?.color}`}>
                  {urgencyLabels[order.urgency]?.label}
                </span>
              </div>

              {/* Meta info */}
              <div className="flex flex-wrap gap-4 text-sm text-slate-400 mb-6">
                <span className="flex items-center gap-1">
                  <MapPinIcon className="w-4 h-4" />
                  {order.city || locationLabels[order.location_type]}
                </span>
                <span className="flex items-center gap-1">
                  <ClockIcon className="w-4 h-4" />
                  {new Date(order.created_at).toLocaleDateString('pl')}
                </span>
                <span className="flex items-center gap-1">
                  <EyeIcon className="w-4 h-4" />
                  {order.views_count} wyświetleń
                </span>
                <span className="flex items-center gap-1">
                  <ChatBubbleLeftRightIcon className="w-4 h-4" />
                  {order.offers_count} ofert
                </span>
              </div>

              {/* Quality score */}
              {order.quality_score && (
                <div className="flex items-center gap-2 mb-6">
                  <div className="flex-1 bg-slate-800 rounded-full h-2">
                    <div 
                      className="h-2 rounded-full bg-gradient-to-r from-emerald-500 to-cyan-500"
                      style={{ width: `${order.quality_score}%` }}
                    />
                  </div>
                  <span className="text-sm font-medium text-emerald-400">
                    {order.quality_score}% jakości
                  </span>
                </div>
              )}

              {/* Budget */}
              <div className="bg-slate-800/50 rounded-lg p-4">
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Budżet</span>
                  <span className="text-2xl font-bold text-emerald-400">
                    {formatBudget(order)}
                  </span>
                </div>
              </div>
            </motion.div>

            {/* Description */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-slate-900 rounded-xl border border-slate-800 p-6"
            >
              <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <DocumentTextIcon className="w-5 h-5 text-emerald-400" />
                Opis zlecenia
              </h2>
              <div className="prose prose-invert max-w-none">
                <p className="text-slate-300 whitespace-pre-wrap">{order.description}</p>
              </div>

              {order.requirements && (
                <div className="mt-6 pt-6 border-t border-slate-800">
                  <h3 className="font-medium mb-3">Wymagania</h3>
                  <p className="text-slate-300 whitespace-pre-wrap">{order.requirements}</p>
                </div>
              )}
            </motion.div>

            {/* Details */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="bg-slate-900 rounded-xl border border-slate-800 p-6"
            >
              <h2 className="text-lg font-semibold mb-4">Szczegóły</h2>
              <dl className="grid grid-cols-2 gap-4">
                <div>
                  <dt className="text-sm text-slate-400">Typ lokalizacji</dt>
                  <dd className="font-medium">{locationLabels[order.location_type]}</dd>
                </div>
                {order.city && (
                  <div>
                    <dt className="text-sm text-slate-400">Miasto</dt>
                    <dd className="font-medium">{order.city}</dd>
                  </div>
                )}
                {order.deadline && (
                  <div>
                    <dt className="text-sm text-slate-400">Termin realizacji</dt>
                    <dd className="font-medium flex items-center gap-1">
                      <CalendarIcon className="w-4 h-4" />
                      {new Date(order.deadline).toLocaleDateString('pl')}
                    </dd>
                  </div>
                )}
                <div>
                  <dt className="text-sm text-slate-400">Typ budżetu</dt>
                  <dd className="font-medium">
                    {order.budget_type === 'fixed' ? 'Stały' : 
                     order.budget_type === 'hourly' ? 'Godzinowy' : 'Do negocjacji'}
                  </dd>
                </div>
                {order.requires_business && (
                  <div className="col-span-2">
                    <dd className="flex items-center gap-2 text-cyan-400">
                      <BuildingOfficeIcon className="w-5 h-5" />
                      Wymagane konto firmowe
                    </dd>
                  </div>
                )}
                {order.requires_verified && (
                  <div className="col-span-2">
                    <dd className="flex items-center gap-2 text-emerald-400">
                      <CheckBadgeIcon className="w-5 h-5" />
                      Wymagana weryfikacja
                    </dd>
                  </div>
                )}
              </dl>
            </motion.div>

            {/* Offers section (for owner) */}
            {isOwner && offers.length > 0 && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                className="bg-slate-900 rounded-xl border border-slate-800 p-6"
              >
                <h2 className="text-lg font-semibold mb-4">
                  Otrzymane oferty ({offers.length})
                </h2>
                <div className="space-y-4">
                  {offers.map((offer) => (
                    <div key={offer.id} className="bg-slate-800/50 rounded-lg p-4">
                      <div className="flex items-start justify-between mb-3">
                        <div className="flex items-center gap-3">
                          {offer.contractor.avatar_url ? (
                            <img src={offer.contractor.avatar_url} alt="" className="w-10 h-10 rounded-full" />
                          ) : (
                            <div className="w-10 h-10 rounded-full bg-slate-700" />
                          )}
                          <div>
                            <p className="font-medium flex items-center gap-1">
                              {offer.contractor.display_name}
                              {offer.contractor.verification_status === 'verified' && (
                                <CheckBadgeIcon className="w-4 h-4 text-emerald-400" />
                              )}
                            </p>
                            <p className="text-sm text-slate-400">
                              {offer.contractor.reviews_count} opinii • 
                              <span className="text-amber-400 ml-1">
                                ★ {offer.contractor.rating_as_contractor?.toFixed(1) || '-'}
                              </span>
                            </p>
                          </div>
                        </div>
                        <span className="text-xl font-bold text-emerald-400">
                          {offer.proposed_price.toLocaleString()} PLN
                        </span>
                      </div>
                      <p className="text-slate-300 text-sm mb-3 line-clamp-3">{offer.message}</p>
                      <div className="flex justify-end gap-2">
                        <button className="px-4 py-2 bg-slate-700 hover:bg-slate-600 rounded-lg text-sm transition-colors">
                          Zobacz profil
                        </button>
                        <button className="px-4 py-2 bg-emerald-500 hover:bg-emerald-600 rounded-lg text-sm font-medium transition-colors">
                          Akceptuj ofertę
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </motion.div>
            )}
          </div>

          {/* Right column - Sidebar */}
          <div className="space-y-6">
            {/* Client info */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-slate-900 rounded-xl border border-slate-800 p-6"
            >
              <h3 className="font-semibold mb-4">Zleceniodawca</h3>
              <div className="flex items-center gap-3 mb-4">
                {order.client.avatar_url ? (
                  <img src={order.client.avatar_url} alt="" className="w-12 h-12 rounded-full" />
                ) : (
                  <div className="w-12 h-12 rounded-full bg-gradient-to-br from-emerald-400 to-cyan-400 flex items-center justify-center text-white font-bold">
                    {order.client.display_name[0]}
                  </div>
                )}
                <div>
                  <p className="font-medium flex items-center gap-1">
                    {order.client.display_name}
                    {order.client.verification_status === 'verified' && (
                      <CheckBadgeIcon className="w-4 h-4 text-emerald-400" />
                    )}
                  </p>
                  {order.client.company_name && (
                    <p className="text-sm text-slate-400 flex items-center gap-1">
                      <BuildingOfficeIcon className="w-4 h-4" />
                      {order.client.company_name}
                    </p>
                  )}
                </div>
              </div>
              
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-slate-400">Zleceń zrealizowanych</span>
                  <span>{order.client.orders_completed}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Na platformie od</span>
                  <span>{new Date(order.client.created_at).toLocaleDateString('pl')}</span>
                </div>
              </div>
            </motion.div>

            {/* Submit offer CTA */}
            {canSubmitOffer && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.2 }}
                className="bg-gradient-to-br from-emerald-500/20 to-cyan-500/20 rounded-xl border border-emerald-500/30 p-6"
              >
                <div className="flex items-center gap-2 mb-3">
                  <ShieldCheckIcon className="w-6 h-6 text-emerald-400" />
                  <span className="font-semibold">Bezpieczna transakcja</span>
                </div>
                <p className="text-sm text-slate-300 mb-4">
                  Płatności zabezpieczone systemem Escrow. Środki są zwalniane dopiero po akceptacji pracy.
                </p>
                
                {!showOfferForm ? (
                  <button
                    onClick={() => setShowOfferForm(true)}
                    className="w-full bg-emerald-500 hover:bg-emerald-600 text-white py-3 rounded-lg font-semibold transition-colors flex items-center justify-center gap-2"
                  >
                    <PaperAirplaneIcon className="w-5 h-5" />
                    Złóż ofertę
                  </button>
                ) : (
                  <div className="space-y-4">
                    <div>
                      <label className="block text-sm text-slate-400 mb-1">Twoja cena (PLN)</label>
                      <input
                        type="number"
                        value={offerPrice}
                        onChange={(e) => setOfferPrice(e.target.value)}
                        placeholder="np. 3500"
                        className="w-full px-4 py-2 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                      />
                    </div>
                    <div>
                      <label className="block text-sm text-slate-400 mb-1">Czas realizacji</label>
                      <input
                        type="text"
                        value={offerDuration}
                        onChange={(e) => setOfferDuration(e.target.value)}
                        placeholder="np. 2 tygodnie"
                        className="w-full px-4 py-2 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                      />
                    </div>
                    <div>
                      <label className="block text-sm text-slate-400 mb-1">Wiadomość</label>
                      <textarea
                        value={offerMessage}
                        onChange={(e) => setOfferMessage(e.target.value)}
                        rows={4}
                        placeholder="Opisz swoje doświadczenie i podejście do realizacji..."
                        className="w-full px-4 py-2 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white resize-none"
                      />
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => setShowOfferForm(false)}
                        className="flex-1 bg-slate-700 hover:bg-slate-600 text-white py-2 rounded-lg transition-colors"
                      >
                        Anuluj
                      </button>
                      <button
                        onClick={() => submitOfferMutation.mutate()}
                        disabled={!offerMessage || !offerPrice || submitOfferMutation.isPending}
                        className="flex-1 bg-emerald-500 hover:bg-emerald-600 disabled:bg-slate-600 disabled:cursor-not-allowed text-white py-2 rounded-lg font-medium transition-colors"
                      >
                        {submitOfferMutation.isPending ? 'Wysyłanie...' : 'Wyślij ofertę'}
                      </button>
                    </div>
                  </div>
                )}
              </motion.div>
            )}

            {!isAuthenticated && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.2 }}
                className="bg-slate-900 rounded-xl border border-slate-800 p-6 text-center"
              >
                <p className="text-slate-400 mb-4">Zaloguj się, aby złożyć ofertę</p>
                <Link
                  to="/logowanie"
                  className="block bg-emerald-500 hover:bg-emerald-600 text-white py-3 rounded-lg font-semibold transition-colors"
                >
                  Zaloguj się
                </Link>
              </motion.div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
