import assert from 'node:assert/strict'
import { test } from 'node:test'

import { parseConfig } from '../config.ts'

test('no file: cc-voice defaults and alt+w', () => {
  const { config, problems } = parseConfig(undefined, {})
  assert.deepEqual(problems, [])
  assert.equal(config.shortcut, 'alt+w')
  assert.equal(config.asrBaseUrl, 'https://api.siliconflow.cn/v1')
  assert.equal(config.asrModel, 'FunAudioLLM/SenseVoiceSmall')
  assert.equal(config.maxSeconds, 120)
  assert.equal(config.fixEnabled, false)
  assert.deepEqual(config.fixExtra, { thinking: { type: 'disabled' } })
  assert.deepEqual(config.asrKey, { key: '', from: '' })
})

test('keys: PI_VOICE_* first, then cc-voice and cc-translate variables, then the file', () => {
  const file = JSON.stringify({ asr_api_key: 'file', fix_api_key: 'ffile' })
  assert.deepEqual(parseConfig(file, {}).config.asrKey, { key: 'file', from: 'asr_api_key' })
  assert.deepEqual(parseConfig(file, { CC_VOICE_API_KEY: 'cc' }).config.asrKey, { key: 'cc', from: 'CC_VOICE_API_KEY' })
  assert.deepEqual(parseConfig(file, { CC_VOICE_API_KEY: 'cc', PI_VOICE_API_KEY: 'pi' }).config.asrKey, { key: 'pi', from: 'PI_VOICE_API_KEY' })
  assert.deepEqual(parseConfig(file, { CC_TRANSLATE_API_KEY: 't' }).config.fixKey, { key: 't', from: 'CC_TRANSLATE_API_KEY' })
  assert.deepEqual(parseConfig(file, { CC_TRANSLATE_API_KEY: 't', PI_VOICE_FIX_API_KEY: 'p' }).config.fixKey, { key: 'p', from: 'PI_VOICE_FIX_API_KEY' })
})

test('fields: hotwords as a list or a string, max_seconds clamped, extra body as object or JSON text', () => {
  const c = parseConfig(JSON.stringify({ shortcut: 'ctrl+shift+v', hotwords: ['pnpm', ' '], max_seconds: 9999, fix_extra_body: '{}', language: 'en' }), {}).config
  assert.equal(c.shortcut, 'ctrl+shift+v')
  assert.deepEqual(c.hotwords, ['pnpm'])
  assert.equal(c.maxSeconds, 600)
  assert.deepEqual(c.fixExtra, {})
  assert.deepEqual(parseConfig(JSON.stringify({ hotwords: 'a，b', max_seconds: 2 }), {}).config.hotwords, ['a', 'b'])
  assert.equal(parseConfig(JSON.stringify({ max_seconds: 2 }), {}).config.maxSeconds, 120)
})

test('problems are reported and the field keeps its default', () => {
  const bad = parseConfig('{oops', {})
  assert.match(bad.problems[0]!, /^pi-voice.json:/)
  assert.equal(bad.config.shortcut, 'alt+w')
  const extra = parseConfig(JSON.stringify({ fix_extra_body: [1] }), {})
  assert.deepEqual(extra.problems, ['fix_extra_body: not a JSON object'])
  assert.deepEqual(extra.config.fixExtra, { thinking: { type: 'disabled' } })
})
