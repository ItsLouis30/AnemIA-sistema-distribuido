import { motion } from 'framer-motion'
import { useState } from 'react'

import { useConversations } from '../hooks/useConversations'
import { clearConversations } from '../lib/db'
import { pageTransition } from '../pageTransition'

export default function History() {
  const { summaries, loading, refresh, remove } = useConversations()
  const [confirmClear, setConfirmClear] = useState(false)

  const clear = async () => {
    await clearConversations()
    setConfirmClear(false)
    await refresh()
  }

  return (
    <motion.div {...pageTransition} className="mx-auto max-w-4xl px-4 py-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-800">Historial de consultas</h2>
          <p className="mt-1 text-sm text-slate-500">Guardado en este navegador durante siete días.</p>
        </div>
        <button className="btn-ghost text-xs" onClick={() => setConfirmClear(true)}
          disabled={summaries.length === 0}>Vaciar historial</button>
      </div>

      {confirmClear && (
        <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm">
          <p>¿Eliminar todas las consultas guardadas en este navegador?</p>
          <div className="mt-2 flex gap-2">
            <button onClick={() => void clear()} className="text-red-700">Eliminar todas</button>
            <button onClick={() => setConfirmClear(false)}>Cancelar</button>
          </div>
        </div>
      )}

      {loading ? <p className="mt-6 text-sm text-slate-500">Cargando…</p> :
        summaries.length === 0 ? <p className="mt-6 text-sm text-slate-500">No hay consultas guardadas.</p> :
        <div className="mt-4 grid gap-2 lg:grid-cols-2">
          {summaries.map((item) => (
            <div key={item.id} className="rounded-xl border border-slate-200 bg-white p-4">
              <p className="font-medium text-slate-700">{item.title}</p>
              <p className="mt-1 text-xs text-slate-500">{item.diagnosisLabel || item.status}</p>
              <div className="mt-2 flex gap-3 text-xs">
                <button onClick={() => void remove(item.id)} className="text-red-700">Eliminar</button>
              </div>
            </div>
          ))}
        </div>}
    </motion.div>
  )
}
