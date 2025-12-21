/**
 * Zlecenie.net - Home Page
 */
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { 
  ShieldCheckIcon, 
  BanknotesIcon, 
  SparklesIcon,
  BuildingOfficeIcon,
  UserGroupIcon,
  ChartBarIcon,
  ArrowRightIcon,
  CheckIcon
} from '@heroicons/react/24/outline'

const features = [
  {
    icon: ShieldCheckIcon,
    title: 'System Escrow',
    description: 'Bezpieczne płatności z depozytem. Środki są chronione do momentu akceptacji pracy.',
    color: 'from-emerald-400 to-emerald-600'
  },
  {
    icon: BuildingOfficeIcon,
    title: 'Weryfikacja firm',
    description: 'Automatyczna weryfikacja przez REGON i KRS. Współpracuj tylko ze sprawdzonymi partnerami.',
    color: 'from-cyan-400 to-cyan-600'
  },
  {
    icon: SparklesIcon,
    title: 'AI-powered formularze',
    description: 'Inteligentny asystent pomoże Ci stworzyć profesjonalne ogłoszenie w kilka minut.',
    color: 'from-violet-400 to-violet-600'
  },
  {
    icon: ChartBarIcon,
    title: 'Quality Score',
    description: 'Ocena jakości ogłoszeń. Lepsze opisy = więcej ofert od najlepszych wykonawców.',
    color: 'from-amber-400 to-amber-600'
  }
]

const plans = [
  {
    name: 'Darmowy',
    price: '0',
    commission: '12%',
    features: [
      'Nieograniczona liczba zleceń',
      'Podstawowa weryfikacja',
      'System Escrow',
      'Wsparcie email'
    ]
  },
  {
    name: 'Pro',
    price: '99',
    commission: '6%',
    popular: true,
    features: [
      'Wszystko z planu Darmowy',
      'Priorytet w wynikach',
      'Rozszerzona weryfikacja',
      'Wsparcie priorytetowe',
      'Statystyki zaawansowane'
    ]
  },
  {
    name: 'Business',
    price: '299',
    commission: '3%',
    features: [
      'Wszystko z planu Pro',
      'Dedykowany opiekun',
      'API dostęp',
      'Faktury automatyczne',
      'Szkolenia i onboarding'
    ]
  }
]

export function HomePage() {
  return (
    <div className="overflow-hidden">
      {/* Hero Section */}
      <section className="relative min-h-[90vh] flex items-center">
        {/* Background */}
        <div className="absolute inset-0 bg-gradient-to-br from-slate-950 via-slate-900 to-emerald-950">
          <div className="absolute inset-0 opacity-30">
            <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-emerald-500 rounded-full blur-[128px]" />
            <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-cyan-500 rounded-full blur-[128px]" />
          </div>
        </div>

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="text-center"
          >
            <h1 className="text-5xl md:text-7xl font-bold mb-6">
              <span className="bg-gradient-to-r from-emerald-400 via-cyan-400 to-emerald-400 bg-clip-text text-transparent">
                Gdzie zlecenie
              </span>
              <br />
              <span className="text-white">staje się umową</span>
            </h1>
            
            <p className="text-xl md:text-2xl text-slate-300 max-w-3xl mx-auto mb-10">
              Bezpieczna platforma B2B łącząca zleceniodawców z wykonawcami. 
              System escrow, weryfikacja firm, inteligentne formularze.
            </p>

            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Link
                to="/dodaj-zlecenie"
                className="group bg-gradient-to-r from-emerald-500 to-emerald-600 hover:from-emerald-600 hover:to-emerald-700 text-white px-8 py-4 rounded-xl font-semibold text-lg transition-all flex items-center justify-center gap-2"
              >
                Dodaj zlecenie
                <ArrowRightIcon className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </Link>
              <Link
                to="/zlecenia"
                className="bg-slate-800 hover:bg-slate-700 text-white px-8 py-4 rounded-xl font-semibold text-lg transition-colors border border-slate-700"
              >
                Przeglądaj zlecenia
              </Link>
            </div>

            {/* Stats */}
            <div className="mt-16 grid grid-cols-2 md:grid-cols-4 gap-8">
              {[
                { value: '5,678', label: 'Użytkowników' },
                { value: '1,234', label: 'Aktywnych zleceń' },
                { value: '890', label: 'Zweryfikowanych firm' },
                { value: '12.3M PLN', label: 'Wartość transakcji' }
              ].map((stat, i) => (
                <motion.div
                  key={stat.label}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.2 + i * 0.1 }}
                  className="text-center"
                >
                  <div className="text-3xl md:text-4xl font-bold text-emerald-400">{stat.value}</div>
                  <div className="text-slate-400 mt-1">{stat.label}</div>
                </motion.div>
              ))}
            </div>
          </motion.div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20 bg-slate-900">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              Dlaczego <span className="text-emerald-400">zlecenie.net</span>?
            </h2>
            <p className="text-xl text-slate-400 max-w-2xl mx-auto">
              Rozwiązujemy problemy, które znasz z innych portali ogłoszeniowych
            </p>
          </motion.div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {features.map((feature, index) => (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
                className="bg-slate-800/50 backdrop-blur rounded-2xl p-8 border border-slate-700 hover:border-emerald-500/50 transition-colors"
              >
                <div className={`w-14 h-14 bg-gradient-to-br ${feature.color} rounded-xl flex items-center justify-center mb-6`}>
                  <feature.icon className="w-7 h-7 text-white" />
                </div>
                <h3 className="text-xl font-semibold mb-3">{feature.title}</h3>
                <p className="text-slate-400">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="py-20 bg-slate-950">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              Jak to działa?
            </h2>
          </motion.div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              {
                step: '01',
                title: 'Opisz zlecenie',
                description: 'AI pomoże Ci stworzyć profesjonalne ogłoszenie z wszystkimi szczegółami.'
              },
              {
                step: '02',
                title: 'Otrzymaj oferty',
                description: 'Zweryfikowani wykonawcy składają oferty z proponowaną ceną i harmonogramem.'
              },
              {
                step: '03',
                title: 'Bezpieczna realizacja',
                description: 'System Escrow chroni Twoje pieniądze do momentu akceptacji pracy.'
              }
            ].map((item, index) => (
              <motion.div
                key={item.step}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
                className="text-center"
              >
                <div className="text-6xl font-bold text-emerald-500/20 mb-4">{item.step}</div>
                <h3 className="text-xl font-semibold mb-3">{item.title}</h3>
                <p className="text-slate-400">{item.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section className="py-20 bg-slate-900">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              Proste i uczciwe ceny
            </h2>
            <p className="text-xl text-slate-400">
              Płacisz prowizję tylko od zrealizowanych zleceń
            </p>
          </motion.div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {plans.map((plan, index) => (
              <motion.div
                key={plan.name}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
                className={`relative bg-slate-800 rounded-2xl p-8 border ${
                  plan.popular 
                    ? 'border-emerald-500 shadow-lg shadow-emerald-500/20' 
                    : 'border-slate-700'
                }`}
              >
                {plan.popular && (
                  <div className="absolute -top-4 left-1/2 -translate-x-1/2 bg-emerald-500 text-white px-4 py-1 rounded-full text-sm font-medium">
                    Najpopularniejszy
                  </div>
                )}
                
                <h3 className="text-xl font-semibold mb-2">{plan.name}</h3>
                <div className="mb-4">
                  <span className="text-4xl font-bold">{plan.price}</span>
                  <span className="text-slate-400"> PLN/mies.</span>
                </div>
                <div className="text-emerald-400 font-medium mb-6">
                  Prowizja: {plan.commission}
                </div>
                
                <ul className="space-y-3 mb-8">
                  {plan.features.map((feature) => (
                    <li key={feature} className="flex items-start gap-2 text-slate-300">
                      <CheckIcon className="w-5 h-5 text-emerald-400 flex-shrink-0 mt-0.5" />
                      {feature}
                    </li>
                  ))}
                </ul>
                
                <Link
                  to="/rejestracja"
                  className={`block text-center py-3 rounded-lg font-medium transition-colors ${
                    plan.popular
                      ? 'bg-emerald-500 hover:bg-emerald-600 text-white'
                      : 'bg-slate-700 hover:bg-slate-600 text-white'
                  }`}
                >
                  Rozpocznij
                </Link>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 bg-gradient-to-r from-emerald-600 to-cyan-600">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <h2 className="text-3xl md:text-4xl font-bold mb-6">
              Gotowy na bezpieczne zlecenia?
            </h2>
            <p className="text-xl text-emerald-100 mb-8">
              Dołącz do tysięcy firm, które już korzystają z naszej platformy
            </p>
            <Link
              to="/rejestracja"
              className="inline-block bg-white text-emerald-600 px-8 py-4 rounded-xl font-semibold text-lg hover:bg-emerald-50 transition-colors"
            >
              Załóż darmowe konto
            </Link>
          </motion.div>
        </div>
      </section>
    </div>
  )
}
