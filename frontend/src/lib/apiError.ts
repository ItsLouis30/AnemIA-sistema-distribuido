const FIELD_LABELS: Record<string, string> = {
  EdadMeses: 'edad',
  Hemoglobina: 'hemoglobina',
  AlturaREN: 'altitud de residencia',
}

interface ValidationIssue {
  loc?: unknown[]
  msg?: string
}

function formatValidationIssue(issue: ValidationIssue): string {
  const rawField = String(issue.loc?.[issue.loc.length - 1] ?? 'dato')
  const field = FIELD_LABELS[rawField] ?? rawField

  if (rawField === 'Hemoglobina') {
    return 'La hemoglobina debe ser mayor que 0 y como máximo 25 g/dL.'
  }
  if (rawField === 'EdadMeses') {
    return 'La edad debe estar entre 6 y menos de 60 meses.'
  }
  if (rawField === 'AlturaREN') {
    return 'La altitud de residencia debe estar entre 1 y 6000 m.s.n.m.'
  }

  const message = issue.msg?.replace(/^Input /, '') ?? 'tiene un valor inválido'
  return `${field}: ${message}.`
}

/** Convierte detalles de FastAPI/Axios en un mensaje que pueda leer el usuario. */
export function formatApiError(error: any, fallback: string): string {
  const detail = error?.response?.data?.detail

  if (Array.isArray(detail)) return detail.map(formatValidationIssue).join(' ')
  if (typeof detail === 'string') return detail
  if (detail && typeof detail === 'object') {
    if (typeof detail.message === 'string') return detail.message
    if (typeof detail.code === 'string') return `Error del servicio: ${detail.code}`
  }
  if (typeof error?.message === 'string' && error.message) return error.message
  return fallback
}
