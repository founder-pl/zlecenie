/**
 * Zlecenie.net - Create Order Page
 */
import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { 
  SparklesIcon,
  CheckCircleIcon,
  ExclamationTriangleIcon,
  LightBulbIcon,
  ArrowRightIcon,
  ArrowLeftIcon
} from '@heroicons/react/24/outline'
import { ordersApi, categoriesApi } from '../api/client'
import type { OrderFormData, Category, AIAnalysis } from '../types'

const steps = [
  { id: 1, name: 'Podstawowe informacje' },
  { id: 2, name: 'Szczegóły' },
  { id: 3, name: 'Podsumowanie' }
]

export function CreateOrderPage() {
  const navigate = useNavigate()
  const [currentStep, setCurrentStep] = useState(1)
  const [aiAnalysis, setAiAnalysis] = useState<AIAnalysis | null>(null)
  
  const { register, handleSubmit, watch, setValue, formState: { errors } } = useForm<OrderFormData>({
    defaultValues: {
      budget_type: 'fixed',
      location_type: 'remote',
      urgency: 'normal',
      requires_business: false,
      requires_verified: false
    }
  })

  const watchedTitle = watch('title')
  const watchedDescription = watch('description')

  // Fetch categories
  const { data: categoriesData } = useQuery({
    queryKey: ['categories'],
    queryFn: () => categoriesApi.list()
  })
  const categories: Category[] = categoriesData?.data?.categories || []

  // Create order mutation
  const createOrderMutation = useMutation({
    mutationFn: (data: OrderFormData) => ordersApi.create(data),
    onSuccess: (response) => {
      toast.success('Zlecenie zostało utworzone!')
      navigate(`/zlecenia/${response.data.id}`)
    },
    onError: () => {
      toast.error('Nie udało się utworzyć zlecenia')
    }
  })

  // AI Analysis (debounced)
  useEffect(() => {
    if (watchedTitle?.length > 10 && watchedDescription?.length > 50) {
      const timer = setTimeout(async () => {
        try {
          // Simulated AI analysis - in production this would call the backend
          setAiAnalysis({
            quality_score: Math.min(100, Math.round(
              (watchedTitle.length / 50 * 30) + 
              (watchedDescription.length / 200 * 50) + 
              20
            )),
            quality_issues: watchedDescription.length < 100 ? ['Opis jest zbyt krótki'] : [],
            suggested_improvements: [
              'Dodaj szczegóły techniczne',
              'Określ preferowany termin realizacji',
              'Podaj przykłady podobnych projektów'
            ],
            summary: watchedDescription.slice(0, 150) + '...'
          })
        } catch (e) {
          // Ignore errors
        }
      }, 1000)
      return () => clearTimeout(timer)
    }
  }, [watchedTitle, watchedDescription])

  const onSubmit = (data: OrderFormData) => {
    if (currentStep < 3) {
      setCurrentStep(currentStep + 1)
    } else {
      createOrderMutation.mutate(data)
    }
  }

  const getQualityColor = (score: number) => {
    if (score >= 80) return 'text-emerald-400'
    if (score >= 60) return 'text-amber-400'
    return 'text-red-400'
  }

  return (
    <div className="min-h-screen bg-slate-950 py-8">
      <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold mb-2">Dodaj nowe zlecenie</h1>
          <p className="text-slate-400">
            AI pomoże Ci stworzyć profesjonalne ogłoszenie
          </p>
        </div>

        {/* Progress Steps */}
        <div className="flex items-center justify-center mb-8">
          {steps.map((step, index) => (
            <div key={step.id} className="flex items-center">
              <div className={`flex items-center justify-center w-10 h-10 rounded-full border-2 transition-colors ${
                currentStep >= step.id 
                  ? 'bg-emerald-500 border-emerald-500 text-white' 
                  : 'border-slate-700 text-slate-500'
              }`}>
                {currentStep > step.id ? (
                  <CheckCircleIcon className="w-6 h-6" />
                ) : (
                  step.id
                )}
              </div>
              {index < steps.length - 1 && (
                <div className={`w-20 h-0.5 mx-2 ${
                  currentStep > step.id ? 'bg-emerald-500' : 'bg-slate-700'
                }`} />
              )}
            </div>
          ))}
        </div>

        <form onSubmit={handleSubmit(onSubmit)}>
          {/* Step 1: Basic Info */}
          {currentStep === 1 && (
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              className="space-y-6"
            >
              <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
                <h2 className="text-xl font-semibold mb-6">Podstawowe informacje</h2>
                
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-slate-300 mb-2">
                      Tytuł zlecenia *
                    </label>
                    <input
                      type="text"
                      {...register('title', { 
                        required: 'Tytuł jest wymagany',
                        minLength: { value: 10, message: 'Minimum 10 znaków' }
                      })}
                      placeholder="np. Stworzenie strony internetowej dla firmy"
                      className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-transparent outline-none text-white placeholder-slate-500"
                    />
                    {errors.title && (
                      <p className="mt-1 text-sm text-red-400">{errors.title.message}</p>
                    )}
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-slate-300 mb-2">
                      Opis zlecenia *
                    </label>
                    <textarea
                      {...register('description', { 
                        required: 'Opis jest wymagany',
                        minLength: { value: 50, message: 'Minimum 50 znaków' }
                      })}
                      rows={6}
                      placeholder="Opisz szczegółowo czego potrzebujesz. Im więcej informacji podasz, tym lepsze oferty otrzymasz..."
                      className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-transparent outline-none text-white placeholder-slate-500 resize-none"
                    />
                    {errors.description && (
                      <p className="mt-1 text-sm text-red-400">{errors.description.message}</p>
                    )}
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-slate-300 mb-2">
                      Kategoria
                    </label>
                    <select
                      {...register('category_id')}
                      className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white appearance-none cursor-pointer"
                    >
                      <option value="">Wybierz kategorię</option>
                      {categories.map((cat) => (
                        <option key={cat.id} value={cat.id}>{cat.name}</option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>

              {/* AI Analysis Panel */}
              {aiAnalysis && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="bg-gradient-to-br from-violet-500/10 to-cyan-500/10 rounded-xl border border-violet-500/30 p-6"
                >
                  <div className="flex items-center gap-2 mb-4">
                    <SparklesIcon className="w-6 h-6 text-violet-400" />
                    <span className="font-semibold">Analiza AI</span>
                  </div>

                  <div className="flex items-center gap-4 mb-4">
                    <div className="flex-1">
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-slate-400">Jakość ogłoszenia</span>
                        <span className={getQualityColor(aiAnalysis.quality_score)}>
                          {aiAnalysis.quality_score}%
                        </span>
                      </div>
                      <div className="bg-slate-800 rounded-full h-2">
                        <div 
                          className="h-2 rounded-full bg-gradient-to-r from-emerald-500 to-cyan-500 transition-all"
                          style={{ width: `${aiAnalysis.quality_score}%` }}
                        />
                      </div>
                    </div>
                  </div>

                  {aiAnalysis.quality_issues.length > 0 && (
                    <div className="mb-4">
                      <p className="text-sm text-amber-400 flex items-center gap-1 mb-2">
                        <ExclamationTriangleIcon className="w-4 h-4" />
                        Do poprawy:
                      </p>
                      <ul className="text-sm text-slate-300 space-y-1">
                        {aiAnalysis.quality_issues.map((issue, i) => (
                          <li key={i}>• {issue}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div>
                    <p className="text-sm text-emerald-400 flex items-center gap-1 mb-2">
                      <LightBulbIcon className="w-4 h-4" />
                      Sugestie:
                    </p>
                    <ul className="text-sm text-slate-300 space-y-1">
                      {aiAnalysis.suggested_improvements.slice(0, 3).map((suggestion, i) => (
                        <li key={i}>• {suggestion}</li>
                      ))}
                    </ul>
                  </div>
                </motion.div>
              )}
            </motion.div>
          )}

          {/* Step 2: Details */}
          {currentStep === 2 && (
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              className="bg-slate-900 rounded-xl border border-slate-800 p-6"
            >
              <h2 className="text-xl font-semibold mb-6">Szczegóły zlecenia</h2>
              
              <div className="space-y-6">
                {/* Budget */}
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">
                    Budżet (PLN)
                  </label>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <input
                        type="number"
                        {...register('budget_min', { min: 0 })}
                        placeholder="Od"
                        className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                      />
                    </div>
                    <div>
                      <input
                        type="number"
                        {...register('budget_max', { min: 0 })}
                        placeholder="Do"
                        className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                      />
                    </div>
                  </div>
                </div>

                {/* Budget type */}
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">
                    Typ wynagrodzenia
                  </label>
                  <div className="grid grid-cols-3 gap-3">
                    {[
                      { value: 'fixed', label: 'Stałe' },
                      { value: 'hourly', label: 'Godzinowe' },
                      { value: 'negotiable', label: 'Do negocjacji' }
                    ].map((type) => (
                      <label
                        key={type.value}
                        className={`flex items-center justify-center px-4 py-3 rounded-lg border cursor-pointer transition-colors ${
                          watch('budget_type') === type.value
                            ? 'border-emerald-500 bg-emerald-500/10 text-emerald-400'
                            : 'border-slate-700 hover:border-slate-600'
                        }`}
                      >
                        <input
                          type="radio"
                          {...register('budget_type')}
                          value={type.value}
                          className="sr-only"
                        />
                        {type.label}
                      </label>
                    ))}
                  </div>
                </div>

                {/* Location type */}
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">
                    Miejsce realizacji
                  </label>
                  <div className="grid grid-cols-3 gap-3">
                    {[
                      { value: 'remote', label: 'Zdalnie' },
                      { value: 'onsite', label: 'Na miejscu' },
                      { value: 'hybrid', label: 'Hybrydowo' }
                    ].map((type) => (
                      <label
                        key={type.value}
                        className={`flex items-center justify-center px-4 py-3 rounded-lg border cursor-pointer transition-colors ${
                          watch('location_type') === type.value
                            ? 'border-emerald-500 bg-emerald-500/10 text-emerald-400'
                            : 'border-slate-700 hover:border-slate-600'
                        }`}
                      >
                        <input
                          type="radio"
                          {...register('location_type')}
                          value={type.value}
                          className="sr-only"
                        />
                        {type.label}
                      </label>
                    ))}
                  </div>
                </div>

                {/* City */}
                {(watch('location_type') === 'onsite' || watch('location_type') === 'hybrid') && (
                  <div>
                    <label className="block text-sm font-medium text-slate-300 mb-2">
                      Miasto
                    </label>
                    <input
                      type="text"
                      {...register('city')}
                      placeholder="np. Warszawa"
                      className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                    />
                  </div>
                )}

                {/* Deadline */}
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">
                    Termin realizacji
                  </label>
                  <input
                    type="date"
                    {...register('deadline')}
                    className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white"
                  />
                </div>

                {/* Urgency */}
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">
                    Pilność
                  </label>
                  <select
                    {...register('urgency')}
                    className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-white appearance-none cursor-pointer"
                  >
                    <option value="low">Niski priorytet</option>
                    <option value="normal">Normalny</option>
                    <option value="high">Pilne</option>
                    <option value="urgent">Bardzo pilne</option>
                  </select>
                </div>

                {/* Requirements */}
                <div className="space-y-3">
                  <label className="flex items-center gap-3 cursor-pointer">
                    <input
                      type="checkbox"
                      {...register('requires_business')}
                      className="w-5 h-5 rounded bg-slate-800 border-slate-700 text-emerald-500 focus:ring-emerald-500"
                    />
                    <span className="text-slate-300">Wymagane konto firmowe</span>
                  </label>
                  <label className="flex items-center gap-3 cursor-pointer">
                    <input
                      type="checkbox"
                      {...register('requires_verified')}
                      className="w-5 h-5 rounded bg-slate-800 border-slate-700 text-emerald-500 focus:ring-emerald-500"
                    />
                    <span className="text-slate-300">Wymagana weryfikacja wykonawcy</span>
                  </label>
                </div>
              </div>
            </motion.div>
          )}

          {/* Step 3: Summary */}
          {currentStep === 3 && (
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              className="bg-slate-900 rounded-xl border border-slate-800 p-6"
            >
              <h2 className="text-xl font-semibold mb-6">Podsumowanie</h2>
              
              <dl className="space-y-4">
                <div>
                  <dt className="text-sm text-slate-400">Tytuł</dt>
                  <dd className="font-medium text-lg">{watch('title')}</dd>
                </div>
                <div>
                  <dt className="text-sm text-slate-400">Opis</dt>
                  <dd className="text-slate-300 whitespace-pre-wrap">{watch('description')}</dd>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <dt className="text-sm text-slate-400">Budżet</dt>
                    <dd className="font-medium text-emerald-400">
                      {watch('budget_min') || watch('budget_max') 
                        ? `${watch('budget_min') || '?'} - ${watch('budget_max') || '?'} PLN`
                        : 'Do uzgodnienia'
                      }
                    </dd>
                  </div>
                  <div>
                    <dt className="text-sm text-slate-400">Lokalizacja</dt>
                    <dd className="font-medium">
                      {watch('location_type') === 'remote' ? 'Zdalnie' :
                       watch('location_type') === 'onsite' ? `Na miejscu (${watch('city') || '-'})` :
                       'Hybrydowo'}
                    </dd>
                  </div>
                </div>
              </dl>

              <div className="mt-6 p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-lg">
                <p className="text-sm text-emerald-400">
                  <CheckCircleIcon className="w-5 h-5 inline mr-2" />
                  Po opublikowaniu zlecenie będzie widoczne dla wykonawców. 
                  Możesz je edytować lub anulować w dowolnym momencie.
                </p>
              </div>
            </motion.div>
          )}

          {/* Navigation Buttons */}
          <div className="mt-6 flex justify-between">
            {currentStep > 1 ? (
              <button
                type="button"
                onClick={() => setCurrentStep(currentStep - 1)}
                className="flex items-center gap-2 px-6 py-3 bg-slate-800 hover:bg-slate-700 rounded-lg transition-colors"
              >
                <ArrowLeftIcon className="w-5 h-5" />
                Wstecz
              </button>
            ) : (
              <div />
            )}
            
            <button
              type="submit"
              disabled={createOrderMutation.isPending}
              className="flex items-center gap-2 px-6 py-3 bg-emerald-500 hover:bg-emerald-600 disabled:bg-slate-600 disabled:cursor-not-allowed rounded-lg font-medium transition-colors"
            >
              {currentStep === 3 ? (
                createOrderMutation.isPending ? 'Tworzenie...' : 'Opublikuj zlecenie'
              ) : (
                <>
                  Dalej
                  <ArrowRightIcon className="w-5 h-5" />
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
