import { motion, useReducedMotion } from 'framer-motion'
import { Check, Copy, User } from 'lucide-react'
import { useState } from 'react'

import { useTypewriter } from '../../hooks/useTypewriter'
import type { MessageRole } from '../../types'
import { BrandMark } from '../brand/BrandLogo'

interface Props {
  role: MessageRole
  content: string | React.ReactNode
  isLast: boolean
}

function renderMarkdown(text: string) {
  const html = text
    .replace(/^### (.*)$/gm, '<h3 class="text-lg font-bold mb-2 mt-3">$1</h3>')
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/^- (.*)$/gm, '<li>$1</li>')
    .replace(/\n/g, '<br/>')

  return {
    __html: html
      .replace(/(<li>.*?<\/li>)/gs, '<ul class="list-disc pl-5 my-2">$1</ul>')
      .replace(/<\/ul><br\/><ul class="list-disc pl-5 my-2">/g, '')
  }
}

export default function ChatMessage({
  role,
  content,
  isLast,
}: Props) {

  const reduce = useReducedMotion()
  const [copied, setCopied] = useState(false)

  const isUser = role === 'user'
  const isAssistant = role === 'assistant'
  const isSystem = role === 'system'
  const isBot = isAssistant || role === 'agent'
  const isString = typeof content === 'string'

  const typeSpeed = reduce ? 0 : 20

  const { displayed, done } = useTypewriter(
    isBot && isLast && isString
      ? content as string
      : '',
    isBot && isLast && isString
      ? typeSpeed
      : 0
  )

  const displayText = isString
    ? (isBot && isLast ? displayed || content : content)
    : content

  const copyMessage = async () => {
    if (!isString) return
    try {
      await navigator.clipboard.writeText(content)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1600)
    } catch {
      // El portapapeles puede estar bloqueado fuera de localhost/HTTPS.
      setCopied(false)
    }
  }

  const bubble = isUser
    ? 'bg-gradient-to-br from-teal-600 to-teal-700 text-white rounded-2xl rounded-br-md shadow-sm shadow-teal-900/20'
    : isSystem
      ? 'bg-amber-50 text-amber-800 rounded-2xl ring-1 ring-amber-200/80 dark:bg-amber-500/10 dark:text-amber-300 dark:ring-amber-500/25'
      : role === 'agent'
        ? 'bg-slate-50 text-slate-600 rounded-2xl rounded-bl-md ring-1 ring-slate-900/[0.06] dark:bg-slate-800/60 dark:text-slate-300 dark:ring-white/10'
        : 'bg-white text-slate-700 rounded-2xl rounded-bl-md ring-1 ring-slate-900/[0.06] shadow-card dark:bg-slate-800 dark:text-slate-200 dark:ring-white/10'

  const align = isUser
    ? 'justify-end'
    : isSystem
      ? 'justify-center'
      : 'justify-start'

  return (
    <motion.div
      initial={{
        opacity: 0,
        y: reduce ? 0 : 12,
        x: reduce ? 0 : isUser ? 10 : -10
      }}
      animate={{
        opacity: 1,
        y: 0,
        x: 0
      }}
      transition={{
        duration: reduce ? 0 : 0.28,
        ease: [0.22, 1, 0.36, 1]
      }}
      className={`flex ${align} gap-2.5 px-4 ${isLast ? '' : 'mb-3'}`}
      role="listitem"
      aria-label={`Mensaje de ${
        isBot
          ? 'AnemIA'
          : isUser
            ? 'usuario'
            : isSystem
              ? 'sistema'
              : 'agente'
      }`}
    >

      {!isUser && !isSystem && (
        <div className="mt-5 flex-shrink-0">
          <BrandMark
            size={30}
            animated={false}
            idle={false}
          />
        </div>
      )}

      <div className={`min-w-0 ${isUser ? 'flex flex-col items-end' : ''} max-w-[82%]`}>

        {isBot && (
          <span className="mb-1 ml-1 block text-[11px] font-bold tracking-wide text-slate-500 dark:text-teal-300">
            AnemIA
          </span>
        )}

        <div className={`group/message flex items-end gap-1.5 ${isUser ? 'flex-row' : ''}`}>

          {isUser && isString && (
            <button
              type="button"
              onClick={() => void copyMessage()}
              aria-label={copied ? 'Mensaje copiado' : 'Copiar mensaje'}
              title={copied ? 'Copiado' : 'Copiar mensaje'}
              className="mb-1 flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-lg text-slate-400 opacity-60 transition hover:bg-slate-100 hover:text-teal-700 hover:opacity-100 focus:opacity-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-500/60 dark:text-slate-500 dark:hover:bg-white/10 dark:hover:text-teal-300"
            >
              {copied ? <Check size={14} aria-hidden="true" /> : <Copy size={14} aria-hidden="true" />}
              <span className="sr-only">{copied ? 'Copiado' : 'Copiar mensaje'}</span>
            </button>
          )}

          <div className={`px-4 py-3 text-sm leading-relaxed ${bubble}`}>

            {typeof displayText === 'string' ? (
              <div
                className="break-words"
                dangerouslySetInnerHTML={renderMarkdown(displayText)}
              />
            ) : (
              displayText
            )}

            {!done && isBot && isLast && (
              <span
                className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-teal-500 align-text-bottom"
                aria-hidden="true"
              />
            )}

          </div>
        </div>

      </div>

      {isUser && (
        <div className="flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-lg bg-slate-700 text-white shadow-sm">
          <User size={14} />
        </div>
      )}

    </motion.div>
  )
}
