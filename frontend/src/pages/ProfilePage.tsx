/**
 * Zlecenie.net - Profile Page
 */
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { motion } from 'framer-motion'
import toast from 'react-hot-toast'
import {
  UserCircleIcon,
  CameraIcon,
  CheckBadgeIcon,
  BuildingOfficeIcon,
  ShieldCheckIcon
} from '@heroicons/react/24/outline'
import { useAuthStore } from '../stores/authStore'
import { usersApi } from '../api/client'

export function ProfilePage() {
  const { user, fetchUser } = useAuthStore()
  const [isEditing, setIsEditing] = useState(false)
  const [isSaving, setIsSaving] = useState(false)

  const { register, handleSubmit, reset } = useForm({
    defaultValues: {
      first_name: user?.first_name || '',
      last_name: user?.last_name || '',
      display_name: user?.display_name || '',
      bio: user?.bio || '',
      phone: '',
      company_name: user?.company_name || '',
      company_address: '',
      company_city: ''
    }
  })

  const onSubmit = async (data: any) => {
    setIsSaving(true)
    try {
      await usersApi.updateProfile(data)
      await fetchUser()
      toast.success('Profil zaktualizowany')
      setIsEditing(false)
    } catch (error) {
      toast.error('Nie udało się zapisać zmian')
    } finally {
      setIsSaving(false)
    }
  }

  const handleVerifyBusiness = async () => {
    const nip = prompt('Podaj NIP firmy (10 cyfr):')
    if (nip && /^\d{10}$/.test(nip)) {
      try {
        await usersApi.verifyBusiness(nip)
        toast.success('Weryfikacja rozpoczęta. Sprawdź email.')
        await fetchUser()
      } catch (error) {
        toast.error('Błąd weryfikacji')
      }
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 py-8">
      <div className="max-w-3xl mx-auto px-4">
        <h1 className="text-3xl font-bold mb-8">Mój profil</h1>

        <div className="bg-slate-900 rounded-2xl border border-slate-800 overflow-hidden">
          {/* Avatar section */}
          <div className="bg-gradient-to-r from-emerald-600 to-cyan-600 h-32 relative">
            <div className="absolute -bottom-12 left-8">
              <div className="relative">
                {user?.avatar_url ? (
                  <img src={user.avatar_url} alt="" className="w-24 h-24 rounded-full border-4 border-slate-900 object-cover" />
                ) : (
                  <div className="w-24 h-24 rounded-full border-4 border-slate-900 bg-slate-800 flex items-center justify-center">
                    <UserCircleIcon className="w-16 h-16 text-slate-600" />
                  </div>
                )}
                <button className="absolute bottom-0 right-0 w-8 h-8 bg-emerald-500 rounded-full flex items-center justify-center hover:bg-emerald-600 transition-colors">
                  <CameraIcon className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>

          <div className="pt-16 px-8 pb-8">
            {/* User info header */}
            <div className="flex items-start justify-between mb-6">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-2xl font-bold">{user?.display_name}</h2>
                  {user?.verification_status === 'verified' && (
                    <CheckBadgeIcon className="w-6 h-6 text-emerald-400" />
                  )}
                </div>
                <p className="text-slate-400">{user?.email}</p>
                <div className="flex items-center gap-4 mt-2">
                  {user?.user_type === 'business' && (
                    <span className="inline-flex items-center gap-1 text-sm text-cyan-400">
                      <BuildingOfficeIcon className="w-4 h-4" />
                      Konto firmowe
                    </span>
                  )}
                  {user?.company_name && (
                    <span className="text-sm text-slate-400">{user.company_name}</span>
                  )}
                </div>
              </div>
              <button
                onClick={() => setIsEditing(!isEditing)}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 rounded-lg transition-colors"
              >
                {isEditing ? 'Anuluj' : 'Edytuj profil'}
              </button>
            </div>

            {/* Verification banner */}
            {user?.verification_status !== 'verified' && user?.user_type === 'business' && (
              <div className="bg-amber-500/10 border border-amber-500/50 rounded-xl p-4 mb-6">
                <div className="flex items-start gap-3">
                  <ShieldCheckIcon className="w-6 h-6 text-amber-400 flex-shrink-0" />
                  <div>
                    <h3 className="font-medium text-amber-400">Zweryfikuj swoją firmę</h3>
                    <p className="text-sm text-slate-400 mt-1">
                      Zweryfikowane firmy otrzymują więcej zleceń i budują większe zaufanie.
                    </p>
                    <button
                      onClick={handleVerifyBusiness}
                      className="mt-3 px-4 py-2 bg-amber-500 hover:bg-amber-600 text-white rounded-lg text-sm font-medium transition-colors"
                    >
                      Zweryfikuj przez NIP
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* Edit form */}
            {isEditing ? (
              <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm text-slate-400 mb-2">Imię</label>
                    <input
                      {...register('first_name')}
                      className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-sm text-slate-400 mb-2">Nazwisko</label>
                    <input
                      {...register('last_name')}
                      className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-sm text-slate-400 mb-2">Nazwa wyświetlana</label>
                  <input
                    {...register('display_name')}
                    className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none"
                  />
                </div>

                <div>
                  <label className="block text-sm text-slate-400 mb-2">O mnie</label>
                  <textarea
                    {...register('bio')}
                    rows={4}
                    className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none resize-none"
                    placeholder="Opisz siebie lub swoją firmę..."
                  />
                </div>

                <button
                  type="submit"
                  disabled={isSaving}
                  className="w-full bg-emerald-500 hover:bg-emerald-600 disabled:bg-emerald-500/50 text-white py-3 rounded-lg font-medium transition-colors"
                >
                  {isSaving ? 'Zapisywanie...' : 'Zapisz zmiany'}
                </button>
              </form>
            ) : (
              <div className="space-y-6">
                <div>
                  <h3 className="text-sm text-slate-400 mb-1">O mnie</h3>
                  <p className="text-slate-300">{user?.bio || 'Brak opisu'}</p>
                </div>

                <div className="grid grid-cols-2 gap-6">
                  <div>
                    <h3 className="text-sm text-slate-400 mb-1">Ocena jako zleceniodawca</h3>
                    <p className="text-xl font-semibold">⭐ {user?.rating_as_client?.toFixed(1) || '-'}</p>
                  </div>
                  <div>
                    <h3 className="text-sm text-slate-400 mb-1">Ocena jako wykonawca</h3>
                    <p className="text-xl font-semibold">⭐ {user?.rating_as_contractor?.toFixed(1) || '-'}</p>
                  </div>
                </div>

                <div>
                  <h3 className="text-sm text-slate-400 mb-1">Zrealizowane zlecenia</h3>
                  <p className="text-xl font-semibold text-emerald-400">{user?.orders_completed || 0}</p>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
