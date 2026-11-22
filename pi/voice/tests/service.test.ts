// Ported from cc-voice tests/service.test.ts (17e4b53) to node:test; the curl tests are gone with curl.
import assert from 'node:assert/strict'
import { test } from 'node:test'

import { fixPrompt, fixTranscript, transcribe, type Deps, type Upload } from '../service.ts'

const asr = { baseUrl: 'https://api.siliconflow.cn/v1/', model: 'FunAudioLLM/SenseVoiceSmall', apiKey: 'k', language: 'auto', hotwords: [] as string[], timeoutMs: 60000 }

function uploader(answer: { status: number; text: string } | Error) {
  const calls: { url: string; key: string; fields: Record<string, string>; file: { path: string; type: string } }[] = []
  const upload: Upload = async (url, key, fields, file) => {
    calls.push({ url, key, fields, file })
    if (answer instanceof Error) throw answer
    return { ...answer, ok: answer.status < 300 }
  }
  return { calls, upload }
}

test('transcribe: posts model and the file to /audio/transcriptions, returns text', async () => {
  const u = uploader({ status: 200, text: '{"text":"hello hello,你好。","language":"Chinese"}' })
  assert.equal(await transcribe(u.upload, asr, '/tmp/a.wav'), 'hello hello,你好。')
  assert.deepEqual(u.calls[0], {
    url: 'https://api.siliconflow.cn/v1/audio/transcriptions',
    key: 'k',
    fields: { model: 'FunAudioLLM/SenseVoiceSmall', response_format: 'json' },
    file: { path: '/tmp/a.wav', type: 'audio/wav' },
  })
})

test('transcribe: a fixed language and hotwords are passed on', async () => {
  const u = uploader({ status: 200, text: '{"text":"x"}' })
  await transcribe(u.upload, { ...asr, language: 'zh', hotwords: ['useEffect', 'pnpm'] }, '/a.wav')
  assert.deepEqual(u.calls[0]!.fields, { model: asr.model, response_format: 'json', language: 'zh', prompt: 'useEffect, pnpm' })
})

test('transcribe: errors name the cause, never the body', async () => {
  await assert.rejects(transcribe(uploader({ status: 401, text: 'secret echo' }).upload, asr, 'a'), { message: 'HTTP 401 (check the API key)' })
  await assert.rejects(transcribe(uploader({ status: 500, text: '' }).upload, asr, 'a'), { message: 'HTTP 500' })
  await assert.rejects(transcribe(uploader(new Error('fetch failed')).upload, asr, 'a'), { message: 'request failed: fetch failed' })
  await assert.rejects(transcribe(uploader({ status: 200, text: '{"nope":1}' }).upload, asr, 'a'), /no text/)
  await assert.rejects(transcribe(uploader({ status: 200, text: '' }).upload, { ...asr, apiKey: '' }, 'a'), /PI_VOICE_API_KEY/)
  await assert.rejects(transcribe(uploader({ status: 200, text: '' }).upload, { ...asr, model: '' }, 'a'), /asr_model/)
})

test('transcribe: a plain-text answer is taken as the transcript', async () => {
  assert.equal(await transcribe(uploader({ status: 200, text: 'plain words' }).upload, asr, 'a'), 'plain words')
})

const fix = { baseUrl: 'https://api.deepseek.com', model: 'deepseek-flash', apiKey: 'fk', extraBody: { thinking: { type: 'disabled' } }, hotwords: ['useEffect'], timeoutMs: 20000 }

function poster(answer: { status: number; content?: string }) {
  const sent: { url: string; body: any; headers: Record<string, string> }[] = []
  const deps: Deps = {
    post: async (url, init) => {
      sent.push({ url, body: JSON.parse(init.body), headers: init.headers })
      return { status: answer.status, ok: answer.status < 300, text: JSON.stringify({ choices: [{ message: { content: answer.content } }] }) }
    },
    delay: () => new Promise<void>(() => {}),
  }
  return { sent, deps }
}

test('fix: a chat completion with the hotwords in the prompt and extra fields merged', async () => {
  const p = poster({ status: 200, content: '<think>x</think>帮我改一下 useEffect 的依赖' })
  assert.equal(await fixTranscript(p.deps, fix, '帮我改一下优思 effect 的依赖'), '帮我改一下 useEffect 的依赖')
  const s = p.sent[0]!
  assert.equal(s.url, 'https://api.deepseek.com/chat/completions')
  assert.equal(s.headers.authorization, 'Bearer fk')
  assert.equal(s.body.model, 'deepseek-flash')
  assert.deepEqual(s.body.thinking, { type: 'disabled' })
  assert.match(s.body.messages[0].content, /useEffect/)
  assert.equal(s.body.messages[1].content, '帮我改一下优思 effect 的依赖')
  assert.doesNotMatch(fixPrompt([]), /Terms the speaker/)
})

test('fix: errors and a missing key', async () => {
  await assert.rejects(fixTranscript(poster({ status: 500 }).deps, fix, 'x'), { message: 'HTTP 500' })
  await assert.rejects(fixTranscript(poster({ status: 200, content: ' ' }).deps, fix, 'x'), /empty answer/)
  await assert.rejects(fixTranscript(poster({ status: 200 }).deps, { ...fix, apiKey: '' }, 'x'), /PI_VOICE_FIX_API_KEY/)
})

test('fix: a request that hangs times out', async () => {
  const deps: Deps = { post: () => new Promise(() => {}), delay: async () => {} }
  await assert.rejects(fixTranscript(deps, fix, 'x'), /timed out after 20s/)
})
