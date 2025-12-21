/**
 * Zlecenie.net - Dashboard Page
 */
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import {
  PlusCircleIcon,
  DocumentTextIcon,
  ChatBubbleLeftRightIcon,
  CurrencyDollarIcon,
  CheckCircleIcon,
  ClockIcon,
  ExclamationTriangleIcon,
  ArrowTrendingUpIcon,
  EyeIcon
} from '@heroicons/react/24/outline'
import { useAuthStore } from '../stores/authStore'
import { ordersApi, offersApi } from '../api/client'
import clsx from 'clsx'

type TabType = 'my-orders' | 'my-offers' | 'statistics'

const statusLabels: Record<string, { label: string; color: string }> = {
  draft: { label: 'Szkic', color: 'bg-slate-500' },
  published: { label: 'Opublikowane', color: 'bg-blue-500' },
  accepting_offers: { label: 'Zbiera oferty', color: 'bg-cyan-500' },
  in_progress: { label: 'W realizacji', color: 'bg-amber-500' },
  completed: { label: 'Zakończone', color: 'bg-emerald-500' },
  cancelled: { label: 'Anulowane', color: 'bg-red-500' },
  pending: { label: 'Oczekuje', color: 'bg-yellow-500' },
  accepted: { label: 'Zaakceptowana', color: 'bg-emerald-500' },
  rejected: { label: 'Odrzucona', color: 'bg-red-500' }
}

export function DashboardPage() {
  const [activeTab, setActiveTab] = useState<TabType>('my-orders')
  const { user } = useAuthStore()

  // Fetch user's orders (as client)
  const { data: ordersData, isLoading: ordersLoading } = useQuery({
    queryKey: ['my-orders'],
    queryFn: () => ordersApi.list({ /* would need a my_orders param */ })
  })

  // Fetch user's offers (as contractor)
  const { data: offersData, isLoading: offersLoading } = useQuery({
    queryKey: ['my-offers'],
    queryFn: () => offersApi.listMy()
  })

  const stats = [
    { label: 'Moje zlecenia', value: ordersData?.data?.total || 0, icon: DocumentTextIcon, color: 'text-blue-400' },
    { label: 'Złożone oferty', value: offersData?.data?.total || 0, icon: ChatBubbleLeftRightIcon, color: 'text-cyan-400' },
    { label: 'Zrealizowane', value: user?.orders_completed || 0, icon: CheckCircleIcon, color: 'text-emerald-400' },
    { label: 'Ocena', value: user?.rating_as_contractor?.toFixed(1) || '-', icon: ArrowTrendingUpIcon, color: 'text-amber-400' }
  ]

  return (
    <div className="min-h-screen bg-slate-950 py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold">Panel użytkownika</h1>
            <p className="text-slate-400 mt-1">Witaj, {user?.first_name}! 👋</p>
          </div>
          <Link
            to="/dodaj-zlecenie"
            className="inline-flex items-center gap-2 bg-emerald-500 hover:bg-emerald-600 text-white px-6 py-3 rounded-xl font-medium transition-colors"
          >
            <PlusCircleIcon className="w-5 h-5" />
            Dodaj nowe zlecenie
          </Link>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {stats.map((stat, i) => (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.1 }}
              className="bg-slate-900 rounded-xl border border-slate-800 p-6"
            >
              <div className="flex items-center gap-3 mb-2">
                <stat.icon className={clsx("w-6 h-6", stat.color)} />
                <span className="text-slate-400 text-sm">{stat.label}</span>
              </div>
              <div className="text-3xl font-bold">{stat.value}</div>
            </motion.div>
          ))}
        </div>

        {/* Tabs */}
        <div className="bg-slate-900 rounded-xl border border-slate-800 overflow-hidden">
          <div className="border-b border-slate-800">
            <div className="flex">
              {[
                { id: 'my-orders', label: 'Moje zlecenia', icon: DocumentTextIcon },
                { id: 'my-offers', label: 'Moje oferty', icon: ChatBubbleLeftRightIcon },
                { id: 'statistics', label: 'Statystyki', icon: ArrowTrendingUpIcon }
              ].map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id as TabType)}
                  className={clsx(
                    "flex items-center gap-2 px-6 py-4 font-medium transition-colors border-b-2 -mb-px",
                    activeTab === tab.id
                      ? "border-emerald-500 text-emerald-400"
                      : "border-transparent text-slate-400 hover:text-white"
                  )}
                >
                  <tab.icon className="w-5 h-5" />
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          <div className="p-6">
            {activeTab === 'my-orders' && (
              <div>
                {ordersLoading ? (
                  <div className="animate-pulse space-y-4">
                    {[1, 2, 3].map(i => (
                      <div key={i} className="h-20 bg-slate-800 rounded-lg" />
                    ))}
                  </div>
                ) : (
                  <div className="space-y-4">
                    {/* Placeholder - would show actual orders */}
                    <div className="text-center py-12 text-slate-400">
                      <DocumentTextIcon className="w-12 h-12 mx-auto mb-4 opacity-50" />
                      <p>Nie masz jeszcze żadnych zleceń</p>
                      <Link to="/dodaj-zlecenie" className="text-emerald-400 hover:text-emerald-300 mt-2 inline-block">
                        Dodaj pierwsze zlecenie →
                      </Link>
                    </div>
                  </div>
                )}
              </div>
            )}

            {activeTab === 'my-offers' && (
              <div>
                {offersLoading ? (
                  <div className="animate-pulse space-y-4">
                    {[1, 2, 3].map(i => (
                      <div key={i} className="h-20 bg-slate-800 rounded-lg" />
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-12 text-slate-400">
                    <ChatBubbleLeftRightIcon className="w-12 h-12 mx-auto mb-4 opacity-50" />
                    <p>Nie złożyłeś jeszcze żadnych ofert</p>
                    <Link to="/zlecenia" className="text-emerald-400 hover:text-emerald-300 mt-2 inline-block">
                      Przeglądaj zlecenia →
                    </Link>
                  </div>
                )}
              </div>
            )}

            {activeTab === 'statistics' && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="bg-slate-800/50 rounded-xl p-6">
                  <h3 className="font-semibold mb-4">Jako zleceniodawca</h3>
                  <div className="space-y-3">
                    <div className="flex justify-between">
                      <span className="text-slate-400">Utworzone zlecenia</span>
                      <span className="font-medium">{user?.orders_created || 0}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Zrealizowane</span>
                      <span className="font-medium text-emerald-400">{user?.orders_completed || 0}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Ocena</span>
                      <span className="font-medium">⭐ {user?.rating_as_client?.toFixed(1) || '-'}</span>
                    </div>
                  </div>
                </div>
                
                <div className="bg-slate-800/50 rounded-xl p-6">
                  <h3 className="font-semibold mb-4">Jako wykonawca</h3>
                  <div className="space-y-3">
                    <div className="flex justify-between">
                      <span className="text-slate-400">Złożone oferty</span>
                      <span className="font-medium">{offersData?.data?.total || 0}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Zrealizowane</span>
                      <span className="font-medium text-emerald-400">{user?.orders_completed || 0}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Ocena</span>
                      <span className="font-medium">⭐ {user?.rating_as_contractor?.toFixed(1) || '-'}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Opinie</span>
                      <span className="font-medium">{user?.reviews_count || 0}</span>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
