// pi-voice's settings: ~/.pi/agent/pi-voice.json (field names as cc-voice's
// plugin options), every field optional. Keys come from the environment
// first, so a key need never be written to disk; the JSON's own key is last.

import { parseHotwords } from './text.ts'

export const DEFAULT_SHORTCUT = 'alt+w'

export type Key = { key: string; from: string }

export type Config = {
  shortcut: string
  asrBaseUrl: string
  asrModel: string
  asrKey: Key
  language: string
  hotwords: string[]
  device: string
  maxSeconds: number
  fixEnabled: boolean
  fixBaseUrl: string
  fixModel: string
  fixKey: Key
  fixExtra: Record<string, unknown>
}

type Env = Record<string, string | undefined>

/** The first of the environment variables that is set, then the JSON field. */
function pickKey(env: Env, vars: string[], field: string, json: unknown): Key {
  for (const name of vars) {
    const v = env[name]?.trim()
    if (v) return { key: v, from: name }
  }
  const own = typeof json === 'string' ? json.trim() : ''
  return own ? { key: own, from: field } : { key: '', from: '' }
}

function str(v: unknown, fallback: string): string {
  return typeof v === 'string' && v.trim() ? v.trim() : fallback
}

/**
 * The config from the file's text (undefined when there is no file) and the
 * environment. Problems are reported, not thrown: a bad field keeps its default.
 */
export function parseConfig(text: string | undefined, env: Env): { config: Config; problems: string[] } {
  const problems: string[] = []
  let raw: Record<string, unknown> = {}
  if (text !== undefined && text.trim()) {
    try {
      const parsed: unknown = JSON.parse(text)
      if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) throw new Error('not a JSON object')
      raw = parsed as Record<string, unknown>
    } catch (err) {
      problems.push(`pi-voice.json: ${(err as Error).message}`)
    }
  }

  const hw = raw.hotwords
  const hotwords = Array.isArray(hw) ? hw.map((w) => String(w).trim()).filter(Boolean) : parseHotwords(typeof hw === 'string' ? hw : '')

  const max = Number(raw.max_seconds ?? 120)
  // 5 s to 10 min: shorter is useless, longer is a forgotten recording.
  const maxSeconds = Number.isFinite(max) && max >= 5 ? Math.min(max, 600) : 120

  let fixExtra: Record<string, unknown> = { thinking: { type: 'disabled' } }
  if (raw.fix_extra_body !== undefined) {
    try {
      const v = typeof raw.fix_extra_body === 'string' ? JSON.parse(raw.fix_extra_body) : raw.fix_extra_body
      if (v === null || typeof v !== 'object' || Array.isArray(v)) throw new Error('not a JSON object')
      fixExtra = v as Record<string, unknown>
    } catch (err) {
      problems.push(`fix_extra_body: ${(err as Error).message}`)
    }
  }

  return {
    problems,
    config: {
      shortcut: str(raw.shortcut, DEFAULT_SHORTCUT),
      asrBaseUrl: str(raw.asr_base_url, 'https://api.siliconflow.cn/v1'),
      asrModel: str(raw.asr_model, 'FunAudioLLM/SenseVoiceSmall'),
      asrKey: pickKey(env, ['PI_VOICE_API_KEY', 'CC_VOICE_API_KEY'], 'asr_api_key', raw.asr_api_key),
      language: str(raw.language, 'auto'),
      hotwords,
      device: str(raw.device, 'auto'),
      maxSeconds,
      fixEnabled: raw.fix_enabled === true,
      fixBaseUrl: str(raw.fix_base_url, 'https://api.deepseek.com'),
      fixModel: str(raw.fix_model, 'deepseek-flash'),
      fixKey: pickKey(env, ['PI_VOICE_FIX_API_KEY', 'CC_VOICE_FIX_API_KEY', 'CC_TRANSLATE_API_KEY'], 'fix_api_key', raw.fix_api_key),
      fixExtra,
    },
  }
}
