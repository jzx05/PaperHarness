// Ported from cc-voice tests/units.test.ts (17e4b53) to node:test.
import assert from 'node:assert/strict'
import { test } from 'node:test'

import { levels, normalize, pcmFromBytes, seconds, wav } from '../audio.ts'
import { messages, uiLang } from '../i18n.ts'
import { alsaDevices, chooseRecorder, realSources, recorderFailure } from '../recorder.ts'
import { cleanTranscript, joinAtCursor, parseHotwords } from '../text.ts'

test('raw s16le bytes become signed samples', () => {
  const pcm = pcmFromBytes(Uint8Array.from([0x01, 0x00, 0xff, 0xff, 0x00, 0x80, 0xff, 0x7f, 0x09]))
  assert.deepEqual(Array.from(pcm), [1, -1, -32768, 32767]) // the odd trailing byte is dropped
  assert.equal(seconds(new Int16Array(8000)), 0.5)
})

test('levels: full scale is 0 dB, half is about -6 dB, silence is -Infinity', () => {
  assert.equal(levels(Int16Array.from([32767, -32768])).peakDb, 0)
  assert.equal(levels(Int16Array.from([16384, -16384])).peakDb, -6)
  assert.equal(levels(Int16Array.from([16384, -16384])).meanDb, -6)
  assert.equal(levels(new Int16Array(10)).peakDb, -Infinity)
})

test('normalize lifts a quiet recording to -3 dB, capped at +30 dB, never quieter', () => {
  const quiet = Int16Array.from([0, 650, -650]) // about -34 dB, the laptop DMIC's level
  const { pcm, gainDb } = normalize(quiet)
  assert.equal(gainDb, 30)
  assert.equal(levels(pcm).peakDb, -4.1)
  const medium = Int16Array.from([3277]) // -20 dB
  assert.equal(normalize(medium).gainDb, 17)
  assert.equal(levels(normalize(medium).pcm).peakDb, -3)
  const loud = Int16Array.from([32000])
  assert.equal(normalize(loud).gainDb, 0)
  assert.equal(normalize(loud).pcm, loud)
  assert.equal(normalize(new Int16Array(4)).gainDb, 0)
})

test('wav: a 44-byte RIFF header, then the samples little-endian', () => {
  const file = wav(Int16Array.from([1, -2]))
  const ascii = (a: number, b: number) => String.fromCharCode(...file.subarray(a, b))
  const v = new DataView(file.buffer)
  assert.equal(file.length, 48)
  assert.equal(ascii(0, 4), 'RIFF')
  assert.equal(v.getUint32(4, true), 40)
  assert.equal(ascii(8, 16), 'WAVEfmt ')
  assert.equal(v.getUint16(20, true), 1)
  assert.equal(v.getUint16(22, true), 1)
  assert.equal(v.getUint32(24, true), 16000)
  assert.equal(v.getUint32(28, true), 32000)
  assert.equal(v.getUint16(34, true), 16)
  assert.equal(ascii(36, 40), 'data')
  assert.equal(v.getUint32(40, true), 4)
  assert.equal(v.getInt16(44, true), 1)
  assert.equal(v.getInt16(46, true), -2)
})

test('transcripts lose SenseVoice tags and stray whitespace', () => {
  assert.equal(cleanTranscript('<|zh|><|NEUTRAL|><|Speech|><|withitn|>帮我  写个测试。 '), '帮我 写个测试。')
  assert.equal(cleanTranscript('  hello hello,你好。\n'), 'hello hello,你好。')
})

test('joinAtCursor spaces Latin from Latin only', () => {
  assert.equal(joinAtCursor('say', 'hello', ''), ' hello')
  assert.equal(joinAtCursor('say ', 'hello', ''), 'hello')
  assert.equal(joinAtCursor('修一下', 'login', ''), 'login')
  assert.equal(joinAtCursor('fix', '登录的 bug', ''), '登录的 bug')
  assert.equal(joinAtCursor('', 'run tests', 'now'), 'run tests ')
  assert.equal(joinAtCursor('', '运行测试', 'now'), '运行测试')
  assert.equal(joinAtCursor('a', '  ', 'b'), '')
})

test('hotwords split on commas of either width and newlines', () => {
  assert.deepEqual(parseHotwords('useEffect, pnpm，Kubernetes、 git rebase\n\n'), ['useEffect', 'pnpm', 'Kubernetes', 'git rebase'])
  assert.deepEqual(parseHotwords(''), [])
})

test('pactl sources: monitors and the null sink are not microphones', () => {
  assert.deepEqual(realSources('2\tauto_null.monitor\tmodule-null-sink.c\ts16le 2ch 44100Hz\tSUSPENDED\n'), [])
  const usb =
    '3\talsa_output.usb-X.analog-stereo.monitor\tmodule-alsa-card.c\ts16le 2ch 44100Hz\tSUSPENDED\n' +
    '4\talsa_input.usb-X.analog-stereo\tmodule-alsa-card.c\ts16le 2ch 48000Hz\tSUSPENDED\n'
  assert.deepEqual(realSources(usb), ['alsa_input.usb-X.analog-stereo'])
})

test('arecord -l, in English or translated, gives plughw devices', () => {
  const zh = '**** CAPTURE 硬體裝置清單 ****\ncard 0: sofhdadsp [sof-hda-dsp], device 6: DMIC (*) []\n  子设备: 1/1\ncard 0: sofhdadsp [sof-hda-dsp], device 7: DMIC16kHz (*) []\n'
  assert.deepEqual(alsaDevices(zh), ['plughw:0,6', 'plughw:0,7'])
  assert.deepEqual(alsaDevices(''), [])
})

const runner = (answers: Record<string, { exitCode: number; stdout: string } | Error>) => async (argv: string[]) => {
  const a = answers[argv[0]!]
  if (!a || a instanceof Error) throw a ?? new Error('ENOENT')
  return { ...a, stderr: '' }
}

test('auto: a real Pulse/PipeWire source wins, recorded by parecord', async () => {
  const r = await chooseRecorder('auto', runner({ pactl: { exitCode: 0, stdout: '4\talsa_input.usb\tm\ts16le\tIDLE\n' } }))
  assert.deepEqual(r.argv('/t/x.raw'), ['parecord', '--raw', '--format=s16le', '--rate=16000', '--channels=1', '--latency-msec=50', '/t/x.raw'])
})

test('auto: no real source, so the first ALSA device by arecord; none, so default', async () => {
  const nul = { exitCode: 0, stdout: '2\tauto_null.monitor\tm\ts16le\tSUSPENDED\n' }
  const r = await chooseRecorder('auto', runner({ pactl: nul, arecord: { exitCode: 0, stdout: 'card 1: X [x], device 0: Y [y]\n' } }))
  assert.deepEqual(r.argv('/t/x.raw'), ['arecord', '-q', '-D', 'plughw:1,0', '-f', 'S16_LE', '-r', '16000', '-c', '1', '-t', 'raw', '/t/x.raw'])
  assert.equal((await chooseRecorder('auto', runner({}))).argv('f')[3], 'default')
})

test('device names: pulse, pulse:<source>, or an ALSA device', async () => {
  const run = runner({})
  assert.equal((await chooseRecorder('pulse', run)).argv('f')[0], 'parecord')
  assert.ok((await chooseRecorder('pulse:mic1', run)).argv('f').includes('--device=mic1'))
  assert.deepEqual((await chooseRecorder('plughw:0,7', run)).argv('f').slice(0, 4), ['arecord', '-q', '-D', 'plughw:0,7'])
})

test('recorder failures: busy, missing, or the last stderr line', () => {
  assert.equal(recorderFailure('arecord: main:850: audio open error: Device or resource busy', 1), 'busy')
  assert.equal(recorderFailure('spawn arecord ENOENT', null), 'missing')
  assert.equal(recorderFailure('line one\nStream error: Connection refused\n', 1), 'Stream error: Connection refused')
  assert.equal(recorderFailure('', 2), 'exit code 2')
})

test('messages follow language: Chinese for auto and zh, English for the rest', () => {
  for (const [l, want] of [['auto', 'zh'], ['zh', 'zh'], ['zh-TW', 'zh'], ['en', 'en'], ['en-US', 'en'], ['ko', 'en']]) assert.equal(uiLang(l!), want)
  assert.equal(messages('zh').recording(65, 120, 'alt+w'), '● 录音中 1:05 / 2:00 · alt+w 停止 · /dictate cancel 取消')
  assert.equal(messages('en').recording(5, 120, 'alt+w'), '● Recording 0:05 / 2:00 · alt+w stops · /dictate cancel')
})
