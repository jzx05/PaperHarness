// pi-voice: speak, and the words land in pi's editor at the cursor. A port of
// the cc-voice Claude Code plugin (github.com/jzx05/cc-voice): alt+w (or the
// `shortcut` in pi-voice.json) starts recording and, pressed again, stops and
// transcribes; /dictate does the same. Nothing is ever sent to the model.
//
// The recorder writes raw 16 kHz mono s16le PCM to a temp file, so stopping it
// at any moment (SIGINT) leaves a usable file. The transcript is pasted, never
// submitted: the user reads it and presses Enter.

import { spawn, execFile, type ChildProcess } from 'node:child_process'
import { mkdirSync, readFileSync } from 'node:fs'
import { readFile, writeFile } from 'node:fs/promises'
import { homedir, tmpdir } from 'node:os'
import { join } from 'node:path'
import type { ExtensionAPI, ExtensionContext } from '@earendil-works/pi-coding-agent'

import { levels, normalize, pcmFromBytes, seconds, wav } from './audio.ts'
import { parseConfig, type Config } from './config.ts'
import { messages, uiLang, type Messages } from './i18n.ts'
import { chooseRecorder, recorderFailure, type Run } from './recorder.ts'
import { fixTranscript, transcribe, VoiceError, type Deps, type Upload } from './service.ts'
import { cleanTranscript, joinAtCursor } from './text.ts'

const WIDGET = 'pi-voice'
const ASR_TIMEOUT_MS = 60_000
const FIX_TIMEOUT_MS = 20_000
/** Shorter recordings are an accidental double press, not speech. */
const MIN_SECONDS = 0.3
const TEST_SECONDS = 3

function configPath(): string {
  return join(process.env.PI_CODING_AGENT_DIR || join(homedir(), '.pi', 'agent'), 'pi-voice.json')
}

function loadConfig(path: string): { config: Config; problems: string[] } {
  let text: string | undefined
  try {
    text = readFileSync(path, 'utf-8')
  } catch {
    text = undefined // no file: every field takes its default
  }
  return parseConfig(text, process.env)
}

const run: Run = (argv) =>
  new Promise((resolve, reject) => {
    execFile(argv[0]!, argv.slice(1), { timeout: 5000, encoding: 'utf-8' }, (err, stdout, stderr) => {
      if (err && (err as NodeJS.ErrnoException).code === 'ENOENT') return reject(err)
      const code = err ? (typeof (err as { code?: unknown }).code === 'number' ? ((err as { code: number }).code) : 1) : 0
      resolve({ exitCode: code, stdout, stderr })
    })
  })

const upload: Upload = async (url, apiKey, fields, file, timeoutMs) => {
  const form = new FormData()
  for (const [k, v] of Object.entries(fields)) form.append(k, v)
  form.append('file', new Blob([await readFile(file.path)], { type: file.type }), 'speech.wav')
  const res = await fetch(url, {
    method: 'POST',
    headers: { authorization: `Bearer ${apiKey}` },
    body: form,
    signal: AbortSignal.timeout(timeoutMs),
  })
  return { status: res.status, ok: res.ok, text: await res.text() }
}

const deps: Deps = {
  post: async (url, init) => {
    const res = await fetch(url, init)
    return { status: res.status, ok: res.ok, text: await res.text() }
  },
  delay: (ms, signal) =>
    new Promise((resolve, reject) => {
      const timer = setTimeout(resolve, ms)
      signal.addEventListener('abort', () => {
        clearTimeout(timer)
        reject(new Error('aborted'))
      })
    }),
}

type Mode = 'dictate' | 'test'
type State =
  | { kind: 'idle' }
  | { kind: 'recording'; mode: Mode; startedAt: number; child: ChildProcess; end: (how: 'stop' | 'cancel') => void }
  | { kind: 'transcribing' }

export default function piVoice(pi: ExtensionAPI) {
  const path = configPath()
  const { config: cfg, problems } = loadConfig(path)
  const t = (): Messages => messages(uiLang(cfg.language))

  let state: State = { kind: 'idle' }
  /** The last recording that may be transcribed again (/dictate retry). */
  let lastFile: string | undefined
  /** The context of the latest press or command; undefined once pi unloads us
   * (/reload, /new, quit), after which a late recorder or answer must not touch it. */
  let ui: ExtensionContext | undefined
  const file = join(tmpdir(), 'pi-voice', `${process.pid}.raw`)

  const show = (lines: string[] | undefined) => ui?.ui.setWidget(WIDGET, lines)
  const notify = (text: string, type: 'info' | 'warning' | 'error' = 'info') => ui?.ui.notify(text, type)

  function toggle(ctx: ExtensionContext) {
    ui = ctx
    if (state.kind === 'recording') return state.end('stop')
    if (state.kind === 'transcribing') return notify(t().stillWorking, 'warning')
    void record('dictate')
  }

  async function record(mode: Mode) {
    if (state.kind !== 'idle') return
    const m = t()
    if (!cfg.asrKey.key) return notify(m.noKey, 'warning')
    mkdirSync(join(tmpdir(), 'pi-voice'), { recursive: true })
    const recorder = await chooseRecorder(cfg.device, run)
    const argv = recorder.argv(file)
    // A cancelled or failed recording is never transcribed again.
    lastFile = undefined

    const child = spawn(argv[0]!, argv.slice(1), { stdio: ['ignore', 'ignore', 'pipe'] })
    let stderr = ''
    child.stderr?.setEncoding('utf-8').on('data', (d: string) => (stderr += d))
    let ended: 'stop' | 'cancel' | undefined
    const limit = mode === 'test' ? TEST_SECONDS : cfg.maxSeconds
    const startedAt = Date.now()
    const draw = () => show([m.recording((Date.now() - startedAt) / 1000, limit, cfg.shortcut)])
    const end = (how: 'stop' | 'cancel') => {
      if (ended) return
      ended = how
      child.kill('SIGINT') // arecord and parecord close the file on SIGINT
    }
    state = { kind: 'recording', mode, startedAt, child, end }
    const timer = setTimeout(() => end('stop'), limit * 1000)
    const ticker = setInterval(draw, 1000)
    draw()
    if (mode === 'test') notify(m.testStart(TEST_SECONDS))

    // 'error' (no such program) comes instead of 'close' when spawning fails.
    const outcome = await new Promise<{ code: number | null; error?: string }>((resolve) => {
      child.once('error', (err) => resolve({ code: null, error: err.message }))
      child.once('close', (code) => resolve({ code }))
    })
    clearTimeout(timer)
    clearInterval(ticker)

    if (ended === 'cancel') {
      state = { kind: 'idle' }
      show(undefined)
      return notify(m.cancelled)
    }
    if (!ended || outcome.error) {
      // The recorder ended on its own: it could not record.
      state = { kind: 'idle' }
      show(undefined)
      const why = recorderFailure(outcome.error ?? stderr, outcome.code)
      return notify(why === 'busy' ? m.busy : why === 'missing' ? m.missing : m.recorderFailed(why), 'error')
    }
    lastFile = file
    await transcribeFile(file, mode, recorder.name)
  }

  async function transcribeFile(raw: string, mode: Mode, recorderName: string) {
    state = { kind: 'transcribing' }
    const m = t()
    show([m.transcribing])
    try {
      const pcm = pcmFromBytes(await readFile(raw))
      if (seconds(pcm) < MIN_SECONDS) return notify(m.tooShort)
      const level = levels(pcm)
      const loud = normalize(pcm)
      const wavPath = raw.replace(/\.raw$/, '') + '.wav'
      await writeFile(wavPath, wav(loud.pcm))
      let text = cleanTranscript(
        await transcribe(
          upload,
          { baseUrl: cfg.asrBaseUrl, model: cfg.asrModel, apiKey: cfg.asrKey.key, language: cfg.language, hotwords: cfg.hotwords, timeoutMs: ASR_TIMEOUT_MS },
          wavPath,
        ),
      )

      if (mode === 'test') {
        const report = m.testReport({ recorder: recorderName, secs: seconds(pcm), ...level, gainDb: loud.gainDb, text })
        return notify((level.peakDb < -20 ? [...report, m.quietHint] : report).join('\n'))
      }
      if (!text) return notify(m.empty, 'warning')

      if (cfg.fixEnabled) {
        show([m.fixing])
        try {
          text = await fixTranscript(
            deps,
            { baseUrl: cfg.fixBaseUrl, model: cfg.fixModel, apiKey: cfg.fixKey.key, extraBody: cfg.fixExtra, hotwords: cfg.hotwords, timeoutMs: FIX_TIMEOUT_MS },
            text,
          )
        } catch (err) {
          notify(m.fixFailed((err as Error).message), 'warning')
        }
      }

      if (!ui) return
      // pi does not tell an extension where the cursor is: the paste goes in at
      // the cursor, and the Latin-word spacing assumes the cursor is at the end.
      ui.ui.pasteToEditor(joinAtCursor(ui.ui.getEditorText(), text, ''))
    } catch (err) {
      const reason = err instanceof VoiceError ? err.message : (err as Error).message
      notify(m.failed(reason), 'error')
    } finally {
      state = { kind: 'idle' }
      show(undefined)
    }
  }

  function configReport(): string {
    const m = t()
    const key = (k: { from: string }) => (k.from ? m.keyFrom(k.from) : m.unset)
    return [
      m.configTitle(path),
      `  shortcut       ${cfg.shortcut}`,
      `  asr_base_url   ${cfg.asrBaseUrl}`,
      `  asr_model      ${cfg.asrModel}`,
      `  asr_api_key    ${key(cfg.asrKey)}`,
      `  language       ${cfg.language}`,
      `  hotwords       ${cfg.hotwords.join(', ') || '-'}`,
      `  device         ${cfg.device}`,
      `  max_seconds    ${cfg.maxSeconds}`,
      `  fix_enabled    ${cfg.fixEnabled}`,
      `  fix_base_url   ${cfg.fixBaseUrl}`,
      `  fix_model      ${cfg.fixModel}`,
      `  fix_api_key    ${key(cfg.fixKey)}`,
      `  fix_extra_body ${JSON.stringify(cfg.fixExtra)}`,
      ...problems.map((p) => `  ! ${p}`),
    ].join('\n')
  }

  pi.registerShortcut(cfg.shortcut as Parameters<ExtensionAPI['registerShortcut']>[0], {
    description: 'pi-voice: start / stop dictation',
    handler: (ctx) => toggle(ctx),
  })

  const SUBS = ['retry', 'cancel', 'test', 'config']
  pi.registerCommand('dictate', {
    description: 'pi-voice: speak into the editor · retry | cancel | test | config',
    getArgumentCompletions: (prefix) => SUBS.filter((s) => s.startsWith(prefix.trim())).map((s) => ({ value: s, label: s })),
    handler: async (args, ctx) => {
      ui = ctx
      const sub = args.trim().toLowerCase()
      if (sub === '') return toggle(ctx)
      if (sub === 'cancel') {
        if (state.kind === 'recording') state.end('cancel')
        return
      }
      if (sub === 'retry') {
        if (state.kind !== 'idle') return notify(t().stillWorking, 'warning')
        if (!lastFile) return notify(t().noRecording, 'warning')
        return void transcribeFile(lastFile, 'dictate', '')
      }
      if (sub === 'test') {
        if (state.kind !== 'idle') return notify(t().notIdle, 'warning')
        return void record('test')
      }
      if (sub === 'config') return notify(configReport())
      notify(t().usage, 'warning')
    },
  })

  pi.on('session_start', (_event, ctx) => {
    ui = ctx
    for (const p of problems) notify(p, 'warning')
  })

  pi.on('session_shutdown', () => {
    // A recording outlives no session: drop it unheard, and let nothing late draw.
    if (state.kind === 'recording') state.end('cancel')
    ui = undefined
  })
}
