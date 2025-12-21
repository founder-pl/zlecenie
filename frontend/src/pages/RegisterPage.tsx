/**
 * Zlecenie.net - Register Page
 */
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { motion } from 'framer-motion'
import { 
  EnvelopeIcon, 
  LockClosedIcon, 
  UserIcon,
  PhoneIcon,
  BuildingOfficeIcon,
  EyeIcon, 
  EyeSlashIcon,
  CheckIcon
} from '@heroicons/react/24/outline'
import { useAuthStore } from '../stores/authStore'
import type { RegisterFormData } from '../types'
import clsx from 'clsx'

export function RegisterPage() {
  const [showPassword, setShowPassword] = useState(false)
  const [userType, setUserType] = useState<'private' | 'business'>('private')
  const { register: registerUser, isLoading, error, clearError } = useAuthStore()
  const navigate = useNavigate()

  const { register, handleSubmit, watch, formState: { errors } } = useForm<RegisterFormData>()
  const password = watch('password')

  const onSubmit = async (data: RegisterFormData) => {
    clearError()
    const success = await registerUser({
      email: data.email,
      password: data.password,
      first_name: data.first_name,
      last_name: data.last_name,
      phone: data.phone,
      user_type: userType,
      company_name: data.company_name,
      nip: data.nip
    })
    if (success) {
      navigate('/panel')
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 py-12 px-4">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-lg"
      >
        {/* Header */}
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-2 mb-6">
            <div className="w-12 h-12 bg-gradient-to-br from-emerald-400 to-emerald-600 rounded-xl flex items-center justify-center">
              <span className="text-2xl font-bold text-white">Z</span>
            </div>
          </Link>
          <h1 className="text-3xl font-bold mb-2">Utwórz konto</h1>
          <p className="text-slate-400">Dołącz do platformy zlecenie.net</p>
        </div>

        {/* Form */}
        <div className="bg-slate-900 rounded-2xl border border-slate-800 p-8">
          {/* Account type selector */}
          <div className="grid grid-cols-2 gap-4 mb-6">
            <button
              type="button"
              onClick={() => setUserType('private')}
              className={clsx(
                "p-4 rounded-xl border-2 transition-all text-left",
                userType === 'private'
                  ? "border-emerald-500 bg-emerald-500/10"
                  : "border-slate-700 hover:border-slate-600"
              )}
            >
              <UserIcon className="w-6 h-6 mb-2 text-emerald-400" />
              <div className="font-medium">Konto prywatne</div>
              <div className="text-sm text-slate-400">Dla osób fizycznych</div>
            </button>
            <button
              type="button"
              onClick={() => setUserType('business')}
              className={clsx(
                "p-4 rounded-xl border-2 transition-all text-left",
                userType === 'business'
                  ? "border-emerald-500 bg-emerald-500/10"
                  : "border-slate-700 hover:border-slate-600"
              )}
            >
              <BuildingOfficeIcon className="w-6 h-6 mb-2 text-cyan-400" />
              <div className="font-medium">Konto firmowe</div>
              <div className="text-sm text-slate-400">Dla firm i działalności</div>
            </button>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
            {error && (
              <div className="bg-red-500/10 border border-red-500/50 text-red-400 px-4 py-3 rounded-lg text-sm">
                {error}
              </div>
            )}

            {/* Name fields */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">Imię</label>
                <input
                  type="text"
                  {...register('first_name', { required: 'Imię jest wymagane' })}
                  className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                  placeholder="Jan"
                />
                {errors.first_name && <p className="mt-1 text-sm text-red-400">{errors.first_name.message}</p>}
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">Nazwisko</label>
                <input
                  type="text"
                  {...register('last_name', { required: 'Nazwisko jest wymagane' })}
                  className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                  placeholder="Kowalski"
                />
                {errors.last_name && <p className="mt-1 text-sm text-red-400">{errors.last_name.message}</p>}
              </div>
            </div>

            {/* Business fields */}
            {userType === 'business' && (
              <>
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">Nazwa firmy</label>
                  <input
                    type="text"
                    {...register('company_name', { required: userType === 'business' ? 'Nazwa firmy jest wymagana' : false })}
                    className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                    placeholder="Moja Firma Sp. z o.o."
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">NIP</label>
                  <input
                    type="text"
                    {...register('nip', { 
                      required: userType === 'business' ? 'NIP jest wymagany' : false,
                      pattern: {
                        value: /^\d{10}$/,
                        message: 'NIP musi mieć 10 cyfr'
                      }
                    })}
                    className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                    placeholder="1234567890"
                  />
                  {errors.nip && <p className="mt-1 text-sm text-red-400">{errors.nip.message}</p>}
                  <p className="mt-1 text-xs text-slate-500">Firma zostanie automatycznie zweryfikowana przez REGON</p>
                </div>
              </>
            )}

            {/* Email */}
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Email</label>
              <div className="relative">
                <EnvelopeIcon className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <input
                  type="email"
                  {...register('email', { 
                    required: 'Email jest wymagany',
                    pattern: { value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i, message: 'Nieprawidłowy email' }
                  })}
                  className="w-full pl-10 pr-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                  placeholder="jan@example.com"
                />
              </div>
              {errors.email && <p className="mt-1 text-sm text-red-400">{errors.email.message}</p>}
            </div>

            {/* Phone */}
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Telefon (opcjonalnie)</label>
              <div className="relative">
                <PhoneIcon className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <input
                  type="tel"
                  {...register('phone')}
                  className="w-full pl-10 pr-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                  placeholder="+48 123 456 789"
                />
              </div>
            </div>

            {/* Password */}
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Hasło</label>
              <div className="relative">
                <LockClosedIcon className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  {...register('password', { 
                    required: 'Hasło jest wymagane',
                    minLength: { value: 8, message: 'Minimum 8 znaków' },
                    pattern: { 
                      value: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)/,
                      message: 'Wymagana: mała litera, duża litera, cyfra'
                    }
                  })}
                  className="w-full pl-10 pr-12 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                  placeholder="••••••••"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
                >
                  {showPassword ? <EyeSlashIcon className="w-5 h-5" /> : <EyeIcon className="w-5 h-5" />}
                </button>
              </div>
              {errors.password && <p className="mt-1 text-sm text-red-400">{errors.password.message}</p>}
            </div>

            {/* Confirm password */}
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Potwierdź hasło</label>
              <input
                type="password"
                {...register('confirmPassword', { 
                  required: 'Potwierdź hasło',
                  validate: value => value === password || 'Hasła nie są identyczne'
                })}
                className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                placeholder="••••••••"
              />
              {errors.confirmPassword && <p className="mt-1 text-sm text-red-400">{errors.confirmPassword.message}</p>}
            </div>

            {/* Terms */}
            <div className="flex items-start gap-3">
              <input
                type="checkbox"
                {...register('acceptTerms', { required: 'Musisz zaakceptować regulamin' })}
                className="mt-1 w-4 h-4 rounded border-slate-600 bg-slate-800 text-emerald-500 focus:ring-emerald-500"
              />
              <label className="text-sm text-slate-400">
                Akceptuję <Link to="/regulamin" className="text-emerald-400 hover:underline">Regulamin</Link> oraz{' '}
                <Link to="/polityka-prywatnosci" className="text-emerald-400 hover:underline">Politykę Prywatności</Link>
              </label>
            </div>
            {errors.acceptTerms && <p className="text-sm text-red-400">{errors.acceptTerms.message}</p>}

            {/* Submit */}
            <button
              type="submit"
              disabled={isLoading}
              className="w-full bg-emerald-500 hover:bg-emerald-600 disabled:bg-emerald-500/50 text-white py-3 rounded-lg font-semibold transition-colors"
            >
              {isLoading ? 'Tworzenie konta...' : 'Utwórz konto'}
            </button>
          </form>
        </div>

        <p className="text-center mt-6 text-slate-400">
          Masz już konto?{' '}
          <Link to="/logowanie" className="text-emerald-400 hover:text-emerald-300 font-medium">
            Zaloguj się
          </Link>
        </p>
      </motion.div>
    </div>
  )
}
